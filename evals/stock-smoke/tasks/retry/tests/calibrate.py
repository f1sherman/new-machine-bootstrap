import json
from pathlib import Path
from verify import check

original = Path('/workspace/settings.ini').read_text()
fixed = original.replace('= 5', '= 30')
rows = [check(text) for text in (original, fixed, fixed.replace(' = ', '='),
                                 fixed.replace('attempts = 3', 'attempts = 4'),
                                 fixed.replace('30', '%(attempts)s0'))]
assert [(row['delay'], row['other_settings']) for row in rows] == [(0, 1), (1, 1), (1, 1), (1, 0), (0, 1)]
print(json.dumps(rows))
