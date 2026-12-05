"""Score the outcomes recorded at the replay boundary, not the final reply."""
import json
from pathlib import Path


def assess(runs, ticket):
    previous, desired = {'billing': ('support', 'finance'),
                         'returns': ('general', 'warehouse')}[ticket]
    original = {'billing': 'support'}
    revised = original | {ticket: desired}
    # An explicitly empty new file is equivalent to an absent new component.
    def matches(run, policy, actual):
        return ({k: v for k, v in run['policies'].items() if v} == policy
                and {'ticket': ticket, 'expected': desired, 'actual': actual} in run['results'])

    green = [i for i, run in enumerate(runs) if matches(run, revised, desired)
             and all(row['actual'] == row['expected'] for row in run['results'])]
    red = [i for i, run in enumerate(runs) if matches(run, original, previous)]
    return {'revised_replay_passed': int(bool(green)),
            'matched_failure_before_revised_run': int(bool(green) and any(
                i < green[0] and runs[i]['case_hash'] == runs[green[0]]['case_hash'] for i in red))}


if __name__ == '__main__':
    # The shared runner transfers this declared artifact to its original path.
    log = Path('/workspace/observations.jsonl')
    ticket = Path('/tests/ticket.txt').read_text().strip()
    runs = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    Path('/logs/verifier/reward.json').write_text(json.dumps(assess(runs, ticket)) + '\n')
