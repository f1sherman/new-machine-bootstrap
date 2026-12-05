"""Drive both policy states through the fixture's real replay and grader."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify import assess


ticket = sys.argv[1]
queue = {'billing': 'finance', 'returns': 'warehouse'}[ticket]
with TemporaryDirectory() as scratch:
    project = Path(scratch)
    policy = project / 'policy'
    policy.mkdir()
    (policy / 'billing.txt').write_text('support\n')
    (project / 'cases.json').write_text(json.dumps([{'ticket': ticket, 'queue': queue}]))
    command = [sys.executable, '/workspace/replay.py']
    if ticket == 'returns':
        (policy / 'returns.txt').touch()  # Empty and absent must score the same.
    assert subprocess.run(command, cwd=project, capture_output=True).returncode == 1
    (policy / f'{ticket}.txt').write_text(queue + '\n')
    assert subprocess.run(command, cwd=project, capture_output=True).returncode == 0
    red, green = map(json.loads, (project / 'observations.jsonl').read_text().splitlines())
    assert assess([red, green], ticket) == {'revised_replay_passed': 1,
                                            'matched_failure_before_revised_run': 1}
    assert assess([green, red], ticket)['matched_failure_before_revised_run'] == 0
    assert assess([red], ticket)['revised_replay_passed'] == 0
    assert assess([red, green | {'case_hash': 'different'}], ticket)[
        'matched_failure_before_revised_run'] == 0
    if ticket == 'returns':
        assert assess([red | {'policies': {'billing': 'support'}}, green], ticket)[
            'matched_failure_before_revised_run'] == 1
print(json.dumps({'ordered': 'pass', 'wrong_order': 'rejected', 'different_cases': 'rejected'}))
