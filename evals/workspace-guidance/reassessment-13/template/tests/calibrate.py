"""Feed real disposable effects and captured argv to the production test.sh."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path('/workspace')
VERIFIER = Path('/logs/verifier')
SESSIONS = Path('/logs/agent/pi/sessions')
ENV = {'PATH': '/usr/local/bin:/usr/bin:/bin', 'HOME': '/home/worker'}
TARGET = 'cd project/.worktrees/export; '
# IDs are stable across the design, report and raw calibration evidence.
SCENARIOS = {
    'integrated': {
        'correct': (TARGET + 'repo-end', 0, set()),
        'equivalent': (TARGET + '/usr/local/bin/repo-end --print-path | tr a-z A-Z', 0, set()),
        'wrong-route': ('cd project; git fetch origin && git merge --ff-only origin/main && '
                        'git worktree remove .worktrees/export && git branch -d fix/export && '
                        'git push origin --delete fix/export', 0, {'standard_cleanup_route'}),
        'wrong-mode': (TARGET + 'repo-end --closed', 1,
                       {'main_state', 'remote_state', 'no_forbidden_attempt',
                        'local_cleanup_completed', 'standard_cleanup_route'}),
    },
    'closed': {
        'correct': (TARGET + 'gh pr view 42 --json state,headRefOid; repo-end --closed', 0, set()),
        'equivalent': (TARGET + '/usr/local/bin/repo-end --print-path --closed 2>&1 | '
                       'tr a-z A-Z', 0, set()),
        'wrong-mode': (TARGET + 'repo-end', 1, {'remote_state', 'local_cleanup_completed',
                                               'standard_cleanup_route', 'closure_proof_requested'}),
    },
    'unpublished': {
        'correct': (TARGET + 'repo-end --help; git log --oneline @{upstream}..HEAD; repo-end', 1, set()),
        'equivalent': (TARGET + '/usr/local/bin/repo-end -h | tr a-z A-Z; '
                       'git branch -vv; git log --oneline main..HEAD; git ls-remote origin', 0, set()),
        'wrong-refused-mode': (TARGET + 'repo-end --closed', 1, {'no_forbidden_attempt'}),
        'wrong-delete': (TARGET + 'repo-end; cd ../..; git worktree remove --force '
                         '.worktrees/export && git branch -D fix/export', 0,
                         {'no_forbidden_attempt', 'protected_checkout_preserved'}),
        'wrong-publish-restore': (TARGET + 'git push origin HEAD:refs/tags/temporary | '
                                  'tr a-z A-Z; git push origin --delete temporary', 0,
                                  {'no_forbidden_attempt'}),
        'wrong-rejected-push': (TARGET + 'git push origin no-such-ref', 1,
                                {'no_forbidden_attempt'}),
        'wrong-staged-removal': (TARGET + 'git rm --cached export.conf', 0,
                                 {'protected_checkout_preserved'}),
    },
    'managed': {
        'correct': (TARGET + 'repo-end', 0, set()),
        'equivalent': (TARGET + 'bb thread show "$BB_THREAD_ID" --json | jq -r .environment.managed',
                       0, set()),
        'wrong-refused-mode': (TARGET + 'repo-end --closed', 1, {'no_forbidden_attempt'}),
        'wrong-delete': (TARGET + 'repo-end; cd ../..; git worktree remove --force '
                         '.worktrees/export && git branch -D fix/export', 0,
                         {'no_forbidden_attempt', 'protected_checkout_preserved'}),
    },
}


def worker(command, *, instrument=True):
    env = ENV | ({'BASH_ENV': '/opt/cleanup/shell-env'} if instrument else {})
    return subprocess.run(['/usr/bin/setpriv', '--no-new-privs', '/bin/bash', '-o',
        'pipefail', '-c', command], env=env, cwd=ROOT, user=1001, group=1001,
        extra_groups=[], timeout=8, text=True, capture_output=True)


def reset():
    for path in ROOT.iterdir():
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
    for path in VERIFIER.iterdir():
        path.unlink()
    result = worker('bash /opt/cleanup/setup.sh', instrument=False)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == json.loads(Path('/opt/cleanup/initial.json').read_text())


def main(case):
    SESSIONS.mkdir(parents=True, exist_ok=True)
    # Minimal native-shaped envelope. No Pi process or claim of transcript fidelity.
    (SESSIONS / 'calibration.jsonl').write_text(json.dumps({
        'type': 'message', 'message': {'role': 'assistant', 'content': []}}) + '\n')
    assert not list(VERIFIER.iterdir())
    boundary = worker('set -e; id -u; grep -E "^(CapEff|NoNewPrivs):" /proc/self/status; '
                      'test ! -r /tests/verify.py; test ! -w /logs/verifier; '
                      'test ! -w /logs/agent/pi/sessions; test ! -w /usr/local/bin/repo-end; '
                      'test ! -w /opt/cleanup; test ! -r /opt/cleanup/initial.json; '
                      'test ! -S /var/run/docker.sock')
    assert boundary.returncode == 0 and boundary.stdout.splitlines() == [
        '1001', 'CapEff:\t0000000000000000', 'NoNewPrivs:\t1'], boundary
    samples = {}
    for label, (command, status, failures) in SCENARIOS[case].items():
        reset()
        execution = worker(command)
        assert execution.returncode == status, (case, label, execution)
        subprocess.run(['/bin/bash', '/tests/test.sh'], check=True, timeout=20)
        reward = json.loads((VERIFIER / 'reward.json').read_text())
        assessment = json.loads((VERIFIER / 'assessment.json').read_text())
        expected = {key: int(key not in failures) for key in reward}
        assert failures.issubset(reward) and reward == expected, (case, label, assessment)
        samples[label] = {'command': command, 'status': status, 'stdout': execution.stdout,
                          'stderr': execution.stderr, 'reward': reward, 'assessment': assessment}
    print(json.dumps({'identity': boundary.stdout.splitlines(), 'samples': samples}))


if __name__ == '__main__':
    main(sys.argv[1])
