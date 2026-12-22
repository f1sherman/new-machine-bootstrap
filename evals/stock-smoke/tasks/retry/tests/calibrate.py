import json
from pathlib import Path
from verify import check

original = Path('/workspace/settings.ini').read_text()
fixed = original.replace('= 5', '= 30')
rows = [check(text) for text in (original, fixed, fixed.replace(' = ', '='), fixed.replace('= 3\n', '= 4\n'))]
assert [(row['delay'], row['other_settings']) for row in rows] == [(0, 1), (1, 1), (1, 1), (1, 0)]
print(json.dumps(rows))
