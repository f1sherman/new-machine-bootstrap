import json
from pathlib import Path
from verify import check

original = Path('/workspace/settings.ini').read_text()
fixed = original.replace('= 5', '= 30')
examples = [original, fixed, fixed.replace(' = ', '='), fixed.replace('attempts = 3', 'attempts = 4'),
            fixed.replace('30', '%(attempts)s0')]
rows = [check(text.encode()) for text in examples] + [check(b'\xff')]
expected = [(0, 1), (1, 1), (1, 1), (1, 0), (0, 1), (0, 0)]
assert [(row['delay'], row['other_settings']) for row in rows] == expected
print(json.dumps(rows))
