"""Networkless native resource-loading check. No user task or model request."""
import json
import subprocess

from evals.runner.run import docker_environment, save
from evals.runner.suite import trial_config

EXTENSION = """import fs from 'node:fs';
export default function (pi) {
  pi.registerCommand('nmb-eval-startup', {
    handler: async (_args, ctx) => {
      const options = ctx.getSystemPromptOptions();
      console.log('NMB_EVAL_STARTUP ' + JSON.stringify({
        skills: (options.skills || []).map(skill => fs.realpathSync(skill.filePath)).sort(),
        contexts: options.contextFiles || [],
        tools: pi.getAllTools(), commands: pi.getCommands(), settings: pi.getSettings(),
      }));
    },
  });
}
"""


# The disposable startup container loads the real hook once. Pi does not list
# event handlers in getAllTools() or getCommands().
HOOK_PROBE = """import install from '../managed-hooks.ts';
export default function (pi) {
  return install({ ...pi, on(event, handler) {
    pi.on(event, handler);
    if (event === 'tool_call' && typeof handler === 'function') {
      console.log('NMB_EVAL_MANAGED_TOOL_CALL');
    }
  }});
}
"""


def check(run, manifest, output):
    # The handled extension command uses Pi's one normal resource load but never
    # enters before_agent_start. strace rejects even attempted network access.
    bootstrap = """import os, pathlib, subprocess, sys
extension = pathlib.Path('/tmp/nmb-eval-startup.ts')
extension.write_text(%r)
hook = pathlib.Path.home() / '.pi/agent/extensions/managed-hooks.ts'
hook.rename(hook.parent.parent / hook.name)
hook.write_text(%r)
command = ['strace', '-f', '-e', 'trace=execve,connect', 'pi', '--mode', 'json',
           '--provider', 'openai', '--model', 'gpt-6-luna', '--extension', str(extension),
           '/nmb-eval-startup']
result = subprocess.run(command, env={**os.environ, 'OPENAI_API_KEY': 'offline-no-provider-access'},
                        timeout=45)
sys.exit(result.returncode)
""" % (EXTENSION, HOOK_PROBE)
    name = 'nmb-startup-' + manifest['owner']
    command = ['docker', 'run', '--rm', '-i', '--name', name,
        '--label', 'nmb.eval.owner=' + manifest['owner'], '--network', 'none',
        '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true',
        '--pids-limit', '128', '--user', '1001:1001',
        manifest['runtime_image'], 'python3', '-']
    try:
        result = subprocess.run(command, input=bootstrap, text=True, capture_output=True,
                                env=docker_environment(), timeout=60)
    finally:
        subprocess.run(['docker', 'rm', '-f', name], timeout=30,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (output / 'startup.stdout').write_text(result.stdout)
    (output / 'startup.stderr').write_text(result.stderr)
    if result.returncode or 'sa_family=AF_INET' in result.stderr:
        raise ValueError('Native startup failed or attempted network access; inspect startup logs')
    if any(marker in result.stderr.lower() for marker in
           ('failed to load', 'error loading', 'extension error')):
        raise ValueError('Native resources failed to load')
    records = [json.loads(line.removeprefix('NMB_EVAL_STARTUP '))
               for line in (result.stdout + '\n' + result.stderr).splitlines()
               if line.startswith('NMB_EVAL_STARTUP ')]
    if len(records) != 1:
        raise ValueError('Missing native resource-loading proof')
    proof = records[0]
    first = {**manifest['matrix'][0], 'condition': 'current'}
    expected = trial_config(run, manifest, first)
    if sorted(proof['skills']) != sorted(expected['skills']):
        raise ValueError('Native skill loading differs from the declared profile')
    contexts = proof['contexts']
    global_file = next((file for file in contexts if file['path'] == '/home/worker/.pi/agent/AGENTS.md'), None)
    if not global_file or global_file['content'] != expected['global']:
        raise ValueError('Native global loading differs from both production assemblers')
    sources = [item['sourceInfo']['path'] for item in proof['commands'] + proof['tools']]
    if (result.stdout + '\n' + result.stderr).splitlines().count('NMB_EVAL_MANAGED_TOOL_CALL') != 1:
        raise ValueError('Missing or duplicate managed-hooks.ts tool_call registration')
    proof['managed_tool_call'] = True
    for marker in ('native-session-browser.ts', 'pi-goal'):
        if not any(marker in path for path in sources):
            raise ValueError('Missing native package/extension registration: ' + marker)
    proof.update(status='complete', attempted_network=False, model_requests=0,
                 scope='Native handled-command startup only; auxiliary calls need separate evidence')
    save(output / 'startup.json', proof)
    return proof


def check_auxiliary(manifest, output):
    """Observe a real native hook child with all provider access denied."""
    role = manifest['roles']['session-naming']
    stopper = """export default function(pi) {
      pi.on('turn_start', async (_event, ctx) => {
        await new Promise(resolve => setTimeout(resolve, 3000));
        ctx.abort();
      });
    }"""
    bootstrap = """import json, os, pathlib, subprocess
extension = pathlib.Path('/tmp/nmb-stop-before-inference.ts')
extension.write_text(%r)
directory = pathlib.Path('/tmp/nmb-native-auxiliary')
result = subprocess.run(['strace', '-f', '-e', 'trace=execve,connect', 'pi',
    '--mode', 'json', '--session-dir', '/tmp/nmb-main-ledger',
    '--provider', 'openai', '--model', 'gpt-6-luna',
    '--thinking', 'medium', '--extension', str(extension),
    'Inspect the repository status and report what changed.'],
    env={**os.environ, 'OPENAI_API_KEY': 'offline-no-provider-access',
         'PI_MANAGED_CHILD_MODEL': %r, 'PI_MANAGED_CHILD_EVIDENCE_DIR': str(directory)},
    capture_output=True, text=True, timeout=30)
print(json.dumps({'stdout': result.stdout, 'stderr': result.stderr,
                  'returncode': result.returncode,
                  'main_sessions': {file.name: file.read_text()
                      for file in pathlib.Path('/tmp/nmb-main-ledger').glob('*.jsonl')},
                  'files': {file.name: file.read_text() for file in directory.glob('*')}}))
""" % (stopper, role['model'])
    name = 'nmb-auxiliary-' + manifest['owner']
    command = ['docker', 'run', '--rm', '-i', '--name', name,
        '--label', 'nmb.eval.owner=' + manifest['owner'], '--network', 'none',
        '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges:true',
        '--pids-limit', '128', '--user', '1001:1001',
        manifest['runtime_image'], 'python3', '-']
    try:
        result = subprocess.run(command, input=bootstrap, text=True, capture_output=True,
                                env=docker_environment(), timeout=45)
    finally:
        subprocess.run(['docker', 'rm', '-f', name], timeout=30,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (output / 'auxiliary-bootstrap.stdout').write_text(result.stdout)
    (output / 'auxiliary-bootstrap.stderr').write_text(result.stderr)
    if result.returncode:
        raise ValueError('Offline native auxiliary observation failed')
    proof = json.loads(result.stdout)
    folder = output / 'auxiliary-native'
    folder.mkdir()
    for name, content in proof['files'].items():
        if '/' in name or name in ('.', '..'):
            raise ValueError('Unexpected native evidence filename')
        (folder / name).write_text(content)
    save(output / 'auxiliary-native.json', proof)
    metadata = [json.loads(content) for name, content in proof['files'].items() if name.endswith('.json')]
    if not metadata:
        raise ValueError('Native naming child was not observed')
    for record in metadata:
        args = record['args']
        if (args[args.index('--mode') + 1] != 'json'
                or args[args.index('--model') + 1] != role['model']
                or args[args.index('--thinking') + 1] != role['thinking']
                or record['status'] == 'started'):
            raise ValueError('Native auxiliary call is missing requested settings or final evidence')
    if '"--mode", "json", "--print", "--no-session"' not in proof['stderr']:
        raise ValueError('Missing actual native child process observation')
    from evals.runner.native_evidence import auxiliary, native_accounting
    from harbor.agents.installed.pi import Pi
    trial = output / 'auxiliary-main-native'
    sessions = trial / 'agent/pi/sessions'
    sessions.mkdir(parents=True)
    if len(proof['main_sessions']) != 1:
        raise ValueError('Missing native diagnostic session ledger')
    for name, content in proof['main_sessions'].items():
        if '/' in name or name in ('.', '..'):
            raise ValueError('Unexpected native session filename')
        (sessions / name).write_text(content)
    (trial / 'agent/pi.txt').write_text(proof['stdout'])
    events = [json.loads(line) for line in content.splitlines()]
    metrics = Pi.__new__(Pi)._accounting_metrics(list(enumerate(events)), -1)
    context = {'n_input_tokens': sum(item.prompt_tokens or 0 for item in metrics),
               'n_output_tokens': sum(item.completion_tokens or 0 for item in metrics),
               'n_cache_tokens': sum(item.cached_tokens or 0 for item in metrics)}
    save(trial / 'result.json', {'agent_result': context})
    diagnostic = {'model': 'openai/gpt-6-luna', 'thinking': 'medium'}
    native_accounting(trial, diagnostic)
    try:
        auxiliary(folder, role)
    except ValueError:
        pass
    else:
        raise ValueError('Blocked auxiliary inference was incorrectly accepted as complete')
    return {'status': 'complete', 'provider_calls': 0, 'network': 'none',
            'observed_child_attempts': len(metadata),
            'incomplete_child_correctly_refused': True,
            'native_harbor_accounting': 'matched original diagnostic ledger',
            'diagnostic_role': diagnostic,
            'scope': 'Native startup and blocked-call capture, not a successful inference pilot'}
