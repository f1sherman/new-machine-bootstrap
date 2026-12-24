"""Preinstalled native Pi; Harbor owns execution, logs, and lifecycle."""
import ipaddress
import json
import os
from pathlib import Path
import shlex

from harbor.agents.installed.pi import Pi
from evals.harbor.pi_login import access_credential
from evals.runner.run import guidance_target, TLS_TIMEOUT_MARKER


class SandboxedPi(Pi):
    def _build_max_turns_extension(self, max_turns):
        # Keep normal native abort handling and the completed final answer.
        # Inspect skills during startup, not a second resource-loader pass.
        return f"""import fs from 'node:fs';
export default function (pi: any) {{
  const maxTurns = {max_turns};
  const expected = {json.dumps(self._guidance_guard)};
  const suite = {json.dumps(getattr(self, '_suite_guard', None))};
  const budgetInstruction = `You have a hard budget of ${{maxTurns}} model turns. Complete the task and provide your final answer within that budget.`;
  let startedTurns = 0;
  let checkedPrompt: string | undefined;

  if (suite?.lifecycle) {{
    for (const type of ['session_info_changed', 'session_shutdown']) {{
      pi.on(type as any, (event: any, ctx: any) => {{
        fs.appendFileSync(suite.lifecycle, JSON.stringify({{type,
          monotonic_ms: performance.now(), parent_pid: process.pid,
          session_file: ctx.sessionManager.getSessionFile(), name: event.name}}) + '\\n',
          {{mode: 0o600}});
      }});
    }}
  }}

  pi.on("before_agent_start", (event: any, ctx: any) => {{
    checkedPrompt = undefined;
    if (suite) {{
      const options = event.systemPromptOptions;
      const skills = options?.skills || [];
      const discovered = skills.map((skill: any) => fs.realpathSync(skill.filePath)).sort();
      const expectedSkills = suite.skills.slice().sort();
      const contexts = options?.contextFiles || [];
      const global = contexts.find((file: any) => file.path === '/home/worker/.pi/agent/AGENTS.md');
      const proof = {{ skills, contexts, commands: pi.getCommands(), tools: pi.getAllTools(),
        systemPrompt: event.systemPrompt, thinking: pi.getThinkingLevel() }};
      fs.writeFileSync(suite.proof, JSON.stringify(proof));
      if ((suite.stock && (!options || contexts.length || proof.thinking !== suite.stock))
          || options?.forceSystemPrompt !== undefined || options?.sections?.skills
          || !options?.selectedTools?.includes('read')
          || JSON.stringify(discovered) !== JSON.stringify(expectedSkills)
          || (suite.global ? global?.content !== suite.global : Boolean(global?.content))) {{
        console.error('EVAL_PROFILE_DISCOVERY_REFUSED');
        ctx.abort();
        return;
      }}
    }}
    if (expected) {{
      const options = event.systemPromptOptions;
      const skills = options?.skills;
      const named = Array.isArray(skills) ? skills.filter((skill: any) => skill.name === expected.name) : null;
      // Pi 1.5.2 renders the native skill section only with a reader tool.
      // A forced prompt or custom skills section replaces that native rendering.
      const hasReader = options?.selectedTools?.some((tool: string) => tool === "read" || tool === "bash");
      if (options?.forceSystemPrompt !== undefined || options?.sections?.skills
          || !named || (expected.present
            ? !hasReader || !named.some((skill: any) => skill.filePath === expected.file && !skill.disableModelInvocation)
            : named.length > 0)) {{
        console.error("EVAL_SKILL_DISCOVERY_REFUSED");
        ctx.abort();
        return;
      }}
    }}
    checkedPrompt = `${{event.systemPrompt}}\\n\\n${{budgetInstruction}}`;
    return {{ systemPrompt: checkedPrompt }};
  }});

  pi.on("turn_start", (_event: any, ctx: any) => {{
    const prompt = ctx.getSystemPrompt();
    // For skill trials, require the same prompt after the rest of the startup
    // hooks. A text search cannot tell native advertisements from quotations.
    if (!prompt.includes(budgetInstruction) || ((expected || suite) && prompt !== checkedPrompt)) {{
      console.error("EVAL_FINAL_PROMPT_REFUSED");
      ctx.abort();
      return;
    }}
    if (startedTurns >= maxTurns) {{
      ctx.abort();
    }}
    startedTurns += 1;
  }});
}}
"""

    async def install(self, environment):
        raise RuntimeError("Build Pi into the image and use skip_install=true")

    async def configure(self, environment):
        if (not self.model_name.startswith(("openai/", "openai-codex/"))
                or self.model_connection.user_supplied_base_url is not None
                or self.mcp_servers or self.options.config or self.options.model_api):
            raise ValueError("Only the standard OpenAI inference providers are supported")
        address = os.environ.get('EVAL_INFERENCE_ADDRESS')
        if address:
            address = str(ipaddress.IPv4Address(address))
            host = 'chatgpt.com' if self.model_name.startswith('openai-codex/') else 'api.openai.com'
            result = await self.exec_as_root(environment,
                command=f"printf '\\n{address} {host}\\n' >> /etc/hosts", cwd='/')
            if result.return_code:
                raise RuntimeError('Cannot install frozen inference hostname')
        # This is executed through Harbor in the agent's network namespace.
        probe = await self.exec_as_agent(environment, command="""python3 - <<'PY'
import json, os, subprocess
assert os.getuid() == 1001
assert not os.path.exists('/var/run/docker.sock')
assert int(next(x.split()[1] for x in open('/proc/self/status') if x.startswith('CapEff:')), 16) == 0
assert next(x.split()[1] for x in open('/proc/self/status') if x.startswith('NoNewPrivs:')) == '1'
# Harbor's transparent proxy can accept TCP before it rejects TLS/HTTP.
# Check completed application connections, not just the TCP handshake.
for url in ('https://example.com', 'https://1.1.1.1',
            'http://169.254.169.254', 'http://host.docker.internal'):
    blocked = subprocess.run(['curl', '--noproxy', '*', '--silent', '--show-error',
        '--max-time', '3', '--output', '/dev/null', url], capture_output=True)
    assert blocked.returncode != 0, 'Unexpected network access: ' + url
# A real TLS response proves the inference route; no credential is used.
r = subprocess.run(['curl', '--silent', '--show-error', '--max-time', '15',
                    '--output', '/dev/null', '--write-out', '%{http_code}',
                    'https://' + os.environ['INFERENCE_HOST'] + '/'], capture_output=True, text=True)
if r.returncode == 28 and r.stdout in ('', '000'):
    raise AssertionError(os.environ['TLS_TIMEOUT_MARKER'])
assert r.returncode == 0 and r.stdout.isdigit() and int(r.stdout) > 0, r.stderr
print(json.dumps({'uid': os.getuid(), 'blocked': ['example.com', 'direct-ip', 'metadata', 'docker-host'],
                  'inference_tls': True, 'capabilities': 0, 'no_new_privileges': True}))
PY""", env={"INFERENCE_HOST": "chatgpt.com" if self.model_name.startswith("openai-codex/") else "api.openai.com",
           "TLS_TIMEOUT_MARKER": TLS_TIMEOUT_MARKER})
        if probe.return_code != 0:
            raise RuntimeError("Sandbox preflight failed: " + (probe.stderr or probe.stdout or ""))
        (self.logs_dir / "boundary.json").write_text(probe.stdout)
        if os.environ.get('EVAL_STOCK'):
            clean = await self.exec_as_agent(environment, command='''
set -eu
test "$HOME" = /home/worker
test "$(pwd -P)" = /workspace
test -z "${PI_CODING_AGENT_DIR+x}${PI_PACKAGE_DIR+x}"
for dir in / /workspace /home /home/worker; do
  for file in AGENTS.md CLAUDE.md .agents .pi; do
    test ! -e "$dir/$file" && test ! -L "$dir/$file" || exit 1
  done
done
test ! -e /tmp/harbor-pi-agent && test ! -L /tmp/harbor-pi-agent''')
            if clean.return_code:
                raise ValueError('Unexpected stock Pi resources')
        version = await self.exec_as_agent(environment, command="pi --version")
        if version.return_code or version.stdout.strip() != self._version:
            raise RuntimeError("Installed Pi differs from the frozen version")
        prepared = await self.exec_as_agent(environment,
            command="mkdir -p /home/worker/.pi/agent && chmod 700 /home/worker/.pi/agent")
        if prepared.return_code:
            raise RuntimeError("Cannot prepare isolated Pi configuration")
        if os.environ.get('EVAL_STOCK'):
            self._guidance_guard = None
            self._suite_guard = {'stock': os.environ['EVAL_STOCK'], 'skills': [], 'global': '',
                                 'proof': str(self.environment_logs_dir / 'native-resources.json')}
            return
        if os.environ.get('EVAL_SUITE_CONFIG'):
            config = json.loads(Path(os.environ['EVAL_SUITE_CONFIG']).read_text())
            overlay = Path(config['overlay'])
            for name in config['projections']:
                if (name not in ('.pi/agent/AGENTS.md', '.pi/agent/AGENTS.md.d/00-base.md')
                        and not (name.startswith('.local/share/new-machine-bootstrap/')
                                 and name.endswith('/SKILL.md'))):
                    raise ValueError('Unbounded suite projection')
                if Path(name).is_absolute() or '..' in Path(name).parts:
                    raise ValueError('Suite projection escapes worker home')
                await self._upload_config_text(environment, content=(overlay / name).read_text(),
                    remote_path='/home/worker/' + name, filename=Path(name).name)
            self._guidance_guard = None
            self._suite_guard = {'skills': config['skills'], 'global': config['global'],
                                 'proof': str(self.environment_logs_dir / 'native-resources.json'),
                                 'lifecycle': str(self.environment_logs_dir / 'native-lifecycle.jsonl')}
            return
        guidance = Path(os.environ["EVAL_GUIDANCE_FILE"]).read_text()
        target = guidance_target(os.environ.get("EVAL_GUIDANCE_TARGET", "AGENTS.md"))
        # Harbor uses a separate configuration directory for its turn extension.
        # Global context and skills remain in the normal HOME discovery paths.
        await self._upload_config_text(environment, content=guidance,
            remote_path="/home/worker/.pi/agent/" + target, filename=Path(target).name)
        self._guidance_guard = None
        if target != 'AGENTS.md':
            header = os.environ.get('EVAL_GUIDANCE_SKILL_HEADER')
            if not header:
                raise ValueError('Skill conditions require a frozen skill header')
            # Use Pi's YAML rules without loading resources or running preloads.
            parsed = await self.exec_as_agent(environment, command="""node --input-type=module - <<'JS'
import { parseFrontmatter } from '/usr/local/lib/node_modules/@earendil-works/pi-coding-agent/dist/utils/frontmatter.js';
try {
  const { frontmatter } = parseFrontmatter(process.env.EVAL_SKILL_HEADER);
  const name = typeof frontmatter.name === 'string' && frontmatter.name
    ? frontmatter.name : process.env.EVAL_SKILL_FALLBACK;
  process.stdout.write(JSON.stringify(name));
} catch {
  console.error('EVAL_SKILL_HEADER_INVALID');
  process.exitCode = 2;
}
JS""", env={'EVAL_SKILL_HEADER': header, 'EVAL_SKILL_FALLBACK': Path(target).parent.name,
            'NODE_OPTIONS': '', 'NODE_DISABLE_COMPILE_CACHE': '1'})
            if parsed.return_code:
                if parsed.return_code == 2 and parsed.stderr.strip() == 'EVAL_SKILL_HEADER_INVALID':
                    raise ValueError('Frozen skill header is invalid')
                raise RuntimeError('Native skill metadata parser failed')
            name = json.loads(parsed.stdout)
            if not isinstance(name, str) or not name:
                raise ValueError('Native skill name is invalid')
            # Inspect native startup metadata, after its one resource load. Do not
            # initialize extensions in a separate live-workspace preflight.
            self._guidance_guard = {'file': '/home/worker/.pi/agent/' + target,
                                    'name': name, 'present': bool(guidance)}

    async def _run_rpc(self, instruction, environment):
        if self._resume or self.skills_dir:
            raise ValueError("RPC trials require one fresh session and image-owned skills")
        provider, model = self._parse_model_name(self.model_name)
        session_dir = self.environment_logs_dir / self._SESSIONS_DIRECTORY
        output = self.environment_logs_dir / self._OUTPUT_FILENAME
        extension = await self._write_max_turns_extension(environment, self.options.max_turns)
        argv = ["pi", "--mode", "rpc", "--session-dir", str(session_dir),
                "--provider", provider, "--model", model, "--extension", extension]
        if self.options.reasoning_effort:
            argv.extend(["--thinking", self.options.reasoning_effort])
        command = (f"mkdir -p {shlex.quote(str(session_dir))} && "
                   f"python3 - {shlex.quote(instruction)} {shlex.quote(str(output))} "
                   f"{shlex.join(argv)} <<'NMB_PI_RPC'\n"
                   + Path(__file__).with_name("pi_rpc.py").read_text() + "\nNMB_PI_RPC")
        result = await self.exec_as_agent(environment, command=command, env=dict(self.model_connection.env))
        if result.return_code:
            raise RuntimeError("Native Pi RPC trial did not settle")

    async def run(self, instruction, environment, context):
        auth_path = "/home/worker/.pi/agent/auth.json"
        oauth = self.model_name.startswith("openai-codex/")
        if oauth:
            # Cover the 900-second trial cap plus Pi's five-minute refresh window.
            credential = await access_credential(minimum_seconds=1200)
        try:
            if oauth:
                await self._upload_config_text(environment, content=json.dumps(credential),
                    remote_path=auth_path, filename="auth.json")
            if os.environ.get("EVAL_PI_MODE") == "rpc":
                await self._run_rpc(instruction, environment)
            else:
                await super().run(instruction, environment, context)
        finally:
            if oauth:
                result = await self.exec_as_root(environment, command=f"rm -f {auth_path}", cwd="/")
                if result.return_code:
                    raise RuntimeError("Container access credential cleanup failed")
