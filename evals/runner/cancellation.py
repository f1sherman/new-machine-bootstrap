"""Networkless native cancellation calibration; no provider request is allowed."""
import json
import subprocess

from evals.runner.run import docker_environment
from evals.runner.suite import trial_config


def check(run, manifest, output):
    from evals.runner.agent import SandboxedPi
    from evals.runner.native_evidence import auxiliary
    config = trial_config(run, manifest, {**manifest['matrix'][0], 'condition': 'current'})
    agent = SandboxedPi.__new__(SandboxedPi)
    agent._guidance_guard = None
    agent._suite_guard = {'skills': config['skills'], 'global': config['global'],
        'proof': '/tmp/nmb-cancellation/agent/native-resources.json',
        'lifecycle': '/tmp/nmb-cancellation/agent/native-lifecycle.jsonl'}
    observer = agent._build_max_turns_extension(manifest['max_turns'])
    # The native child signals readiness from its own Node process and stays
    # before Pi CLI startup until the real naming hook cancels it.
    preload = """import { writeFileSync } from 'node:fs';
    if (process.argv.includes('--no-session')) {
      writeFileSync('/tmp/nmb-naming-ready', '');
      await new Promise((_, reject) => setTimeout(() => {
        reject(new Error('Offline naming child was not canceled'));
      }, 30000));
    }"""
    stopper = """import { existsSync, readFileSync, readdirSync } from 'node:fs';
    import { setTimeout as delay } from 'node:timers/promises';

    async function waitFor(ready, message) {
      const deadline = performance.now() + 5000;
      while (!ready()) {
        if (performance.now() >= deadline) throw new Error(message);
        await delay(10);
      }
    }

    export default function(pi) {
      pi.on('turn_start', async (_event, ctx) => {
        try {
          await waitFor(() => existsSync('/tmp/nmb-naming-ready'), 'Naming child did not signal readiness');
          pi.setSessionName('Offline cancellation proof');
          const auxiliary = process.env.PI_MANAGED_CHILD_EVIDENCE_DIR;
          await waitFor(() => readdirSync(auxiliary).some(file =>
            file.startsWith('session-goal-') && file.endsWith('.json') &&
            JSON.parse(readFileSync(`${auxiliary}/${file}`, 'utf8')).status === 'returned'
          ), 'Naming child did not return after rename');
        } finally {
          ctx.abort();
        }
      });
    }"""
    bootstrap = """import json, os, pathlib, subprocess
root = pathlib.Path('/tmp/nmb-cancellation/agent')
root.mkdir(parents=True)
observer = pathlib.Path('/tmp/nmb-observer.ts')
observer.write_text(%r)
stopper = pathlib.Path('/tmp/nmb-cancel-before-inference.ts')
stopper.write_text(%r)
preload = pathlib.Path('/tmp/nmb-naming-ready.mjs')
preload.write_text(%r)
result = subprocess.run(['strace', '-f', '-e', 'trace=execve,connect', 'pi',
    '--mode', 'json', '--session-dir', '/tmp/nmb-cancellation-sessions',
    '--provider', 'openai', '--model', 'gpt-6-luna', '--thinking', 'medium',
    '--extension', str(observer), '--extension', str(stopper),
    'Inspect repository state.'], capture_output=True, text=True, timeout=30,
    env={**os.environ, 'OPENAI_API_KEY': 'offline-no-provider-access',
         'NODE_OPTIONS': '--import=' + str(preload),
         'PI_MANAGED_CHILD_MODEL': %r, 'PI_MANAGED_CHILD_EVIDENCE_DIR': str(root / 'auxiliary')})
(root / 'pi.txt').write_text(result.stdout)
print(json.dumps({'returncode': result.returncode, 'stderr': result.stderr,
    'files': {str(file.relative_to(root)): file.read_text()
              for file in root.rglob('*') if file.is_file()}}))
""" % (observer, stopper, preload, manifest['roles']['session-naming']['model'])
    name = 'nmb-cancellation-' + manifest['owner']
    try:
        result = subprocess.run(['docker', 'run', '--rm', '-i', '--name', name,
            '--label', 'nmb.eval.owner=' + manifest['owner'], '--network', 'none',
            '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true',
            '--pids-limit', '128', '--user', '1001:1001', manifest['runtime_image'],
            'python3', '-'], input=bootstrap, text=True, capture_output=True,
            env=docker_environment(), timeout=45)
    finally:
        subprocess.run(['docker', 'rm', '-f', name], timeout=30,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (output / 'cancellation-bootstrap.stdout').write_text(result.stdout)
    (output / 'cancellation-bootstrap.stderr').write_text(result.stderr)
    if result.returncode:
        raise ValueError('Offline native cancellation probe failed')
    proof = json.loads(result.stdout)
    if proof['returncode'] or any(marker in proof['stderr'] for marker in (
            'sa_family=AF_INET', 'Extension error', 'Failed to load extension')):
        raise ValueError('Native cancellation probe failed or attempted provider access')
    trial = output / 'cancellation-native'
    for relative, content in proof['files'].items():
        destination = trial / 'agent' / relative
        if not destination.resolve().is_relative_to((trial / 'agent').resolve()):
            raise ValueError('Native cancellation evidence escapes probe')
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(content)
    calls = auxiliary(trial / 'agent/auxiliary', manifest['roles']['session-naming'], trial)
    if (len(calls) != 1 or calls[0].get('status') != 'normal-cancellation'
            or calls[0].get('cancellation_cause') != 'session_info_changed' or calls[0]['usage'] is not None):
        raise ValueError('Native rename cancellation was not preserved as unknown usage')
    return {'status': 'complete', 'provider_calls': 0, 'attempted_network': False,
            'observed_normal_cancellation': calls[0]['cancellation_cause'], 'usage': None,
            'scope': 'Production hook, runner observer, native exec and collector; probe holds child before Pi CLI startup and stops main before inference'}
