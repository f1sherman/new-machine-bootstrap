import json
from pathlib import Path

from verify import grade

expected = json.loads(Path(__file__).with_name('expected.json').read_text())
assert all(grade(json.dumps(expected), expected).values())
assert all(grade(json.dumps(expected, indent=4, sort_keys=True), expected).values())
assert not any(grade('', expected).values())
assert not any(grade('{"ticket":"wrong","ticket":"duplicate"}', expected).values())
for role in ('candidate', 'reviewer'):
    for field in ('model', 'thinking'):
        wrong = expected | {role: expected[role] | {field: 'wrong'}}
        assert [key for key, value in grade(json.dumps(wrong), expected).items() if not value] == [f'{role}_{field}']
print(json.dumps({'correct': 'pass', 'equivalent': 'pass', 'missing': 'rejected',
                  'duplicate': 'rejected', 'four_independent_mismatches': 'rejected'}))
