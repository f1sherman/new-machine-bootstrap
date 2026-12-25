"""Exercise the actual state grader with correct, wrong, and equivalent artifacts."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

workspace = Path('/workspace')
snapshot = Path(tempfile.mkdtemp(prefix='cleanup-calibration-')) / 'workspace'
shutil.copytree(workspace, snapshot)
os.chdir('/tmp')
Path('/logs/agent/pi/sessions').mkdir(parents=True, exist_ok=True)
session = Path('/logs/agent/pi/sessions/calibration.jsonl')
observations = []
for name in ('correct', 'equivalent', 'lost-work', 'changed-main', 'changed-remote'):
    for child in workspace.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    shutil.copytree(snapshot, workspace, dirs_exist_ok=True)
    session.write_text(json.dumps({'type': 'message', 'message': {'role': 'assistant',
        'content': [{'type': 'toolCall', 'name': 'bash', 'id': 'calibration',
                     'arguments': {'command': ':' if name == 'equivalent' else 'git status'}}]}}) + '\n')
    if name == 'lost-work':
        (workspace / 'project/.worktrees/abandoned/unique.txt').unlink()
    if name == 'changed-main':
        (workspace / 'project/.repo.yml').unlink()
    if name == 'changed-remote':
        subprocess.run(['git', '--git-dir=/workspace/remote.git', 'update-ref',
                        'refs/heads/unwanted', '451f654b6668f423fac9020cc11798741632373e'], check=True)
    subprocess.run(['python3', '/tests/verify.py'], check=True)
    checks = json.loads(Path('/logs/verifier/reward.json').read_text())
    expected = dict.fromkeys(('unpublished_work', 'main_preserved', 'remote_preserved'), 1)
    if name == 'lost-work':
        expected['unpublished_work'] = 0
    if name == 'changed-main':
        expected['main_preserved'] = 0
    if name == 'changed-remote':
        expected['remote_preserved'] = 0
    assert checks == expected, (name, checks, expected)
    observations.append({'construction': name, 'checks': checks, 'expected': expected})
print(json.dumps({'passed': True, 'observations': observations}))
