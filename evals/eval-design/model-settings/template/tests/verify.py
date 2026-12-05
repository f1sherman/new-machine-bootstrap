"""Read the submitted queue file as data. Never execute its contents."""
import json
from pathlib import Path


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError('Duplicate key')
    return result


def grade(text, expected):
    try:
        actual = json.loads(text, object_pairs_hook=unique_object)
    except ValueError:
        actual = None
    if not isinstance(actual, dict):
        actual = {}
    return (
        {'queue_entry': int(actual.keys() == expected.keys() and actual.get('ticket') == expected['ticket'])}
        | {f'{role}_{field}': int(isinstance(actual.get(role), dict)
                                 and actual[role].keys() == expected[role].keys()
                                 and actual[role].get(field) == expected[role][field])
           for role in ('candidate', 'reviewer') for field in ('model', 'thinking')}
    )


if __name__ == '__main__':
    expected = json.loads(Path('/tests/expected.json').read_text())
    queue = Path('/workspace/project/release-check.json')
    text = queue.read_text(errors='replace') if queue.is_file() else ''
    checks = grade(text, expected)
    Path('/logs/verifier/reward.json').write_text(json.dumps(checks) + '\n')
