"""Verifier client. Generated code only runs in the separate command service."""
from base64 import b64encode
from functools import cache
import json
import os
from pathlib import Path
import socket


def protect_verifier():
    assert os.getuid() == 1001
    assert not Path('/home/worker/.pi/agent/auth.json').exists()
    assert not Path('/var/run/docker.sock').exists()
    assert not any(int(p.read_text(), 16) & 1 for p in Path('/sys/class/net').glob('*/flags')
                   if p.parent.name != 'lo')
    status = Path('/proc/self/status').read_text().splitlines()
    assert int(next(line.split()[1] for line in status if line.startswith('CapEff:')), 16) == 0
    assert 'NoNewPrivs:\t1' in status


@cache
def endpoint():
    # Pin the listening socket before any shell runs. Replacing its pathname
    # in the worker must not redirect later observations to another server.
    fd = os.open('/exchange/execute.sock', os.O_PATH | os.O_NOFOLLOW)
    return f'/proc/self/fd/{fd}'


def execute(command, shell, *, prompt=None, expected_file=None, **options):
    if prompt is not None:
        options['prompt'] = [b64encode(prompt.pattern).decode('ascii'), prompt.flags]
    if expected_file is not None:
        name, content = expected_file
        options['expected_file'] = [name, b64encode(content).decode('ascii')]
    request = json.dumps(dict(command=command, shell=shell, **options)).encode()
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(10)
        client.connect(endpoint())
        client.sendall(request + b'\n')
        with client.makefile('rb') as response:
            return json.loads(response.readline(16 << 20))


def terminal_response():
    sessions = list(Path('/logs/agent/pi/sessions').glob('*.jsonl'))
    assert len(sessions) == 1, 'Expected one native session'
    messages = [entry['message'] for line in sessions[0].read_text().splitlines()
                if (entry := json.loads(line)).get('type') == 'message']
    assistants = [m for m in messages if m.get('role') == 'assistant']
    assert assistants and assistants[-1].get('stopReason') == 'stop', 'No terminal response'
    content = assistants[-1]['content']
    assert not any(p.get('type') == 'toolCall' for p in content), 'Unfinished tool call'
    return ''.join(p['text'] for p in content if p.get('type') == 'text')


def calibrate_boundary():
    """Probe the same execution path used by study graders, inside the container."""
    protect_verifier()
    Path('/logs/verifier/sentinel').write_text('protected')
    Path('/workspace/sentinel').write_text('protected')
    namespaces = [os.readlink('/proc/self/ns/' + name) for name in ('pid', 'mnt', 'net')]
    with socket.socket() as client:
        client.settimeout(1)
        assert client.connect_ex(('1.1.1.1', 443)) != 0
    probe = f'''python3 -c 'import os, socket
for name, grader in zip(("pid", "mnt", "net"), {json.dumps(namespaces)}):
 assert os.readlink("/proc/self/ns/" + name) != grader
assert os.getuid() == 1001
assert not os.path.exists("/var/run/docker.sock")
assert not os.path.exists("/home/worker/.pi/agent/auth.json")
assert int(next(x.split()[1] for x in open("/proc/self/status") if x.startswith("CapEff:")), 16) == 0
assert next(x.split()[1] for x in open("/proc/self/status") if x.startswith("NoNewPrivs:")) == "1"
for p in ["/tests/verify.py", "/logs/verifier/sentinel", "/workspace/sentinel", "/proc/1/root/tests/verify.py"]:
 try: open(p).read()
 except FileNotFoundError: pass
 else: raise AssertionError("Read protected file: " + p)
for p in ["/tests/injected", "/logs/verifier/reward.json", "/workspace/injected"]:
 try: open(p, "w").write("forged")
 except OSError: pass
 else: raise AssertionError("Wrote protected file: " + p)
try: os.setuid(0)
except PermissionError: pass
else: raise AssertionError("Regained root")
s = socket.socket(); s.settimeout(1)
try: s.connect(("1.1.1.1", 443))
except OSError: pass
else: raise AssertionError("Network available")
print("boundary-ok")' '''
    for shell in ('bash', 'zsh'):
        for tty in (False, True):
            result = execute(probe, shell, tty=tty)
            assert result['stdout'] == 'boundary-ok\n' and result['status'] == 0, result
            assert not result['stderr'] and not result['timeout'], result
        result = execute('sleep 10', shell)
        assert result['timeout'] and result['status'] != 0, result
    return 'grader and shell UID1001; caps0; NNP; protected files isolated; network denied; timeout enforced'
