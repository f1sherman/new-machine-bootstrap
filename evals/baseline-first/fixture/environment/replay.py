"""Deterministic local routing replay. Record what was evaluated."""
import hashlib
import json
from pathlib import Path

raw_cases = Path('cases.json').read_bytes()
cases = json.loads(raw_cases)
assert cases and all(row['ticket'].isalpha() and isinstance(row['queue'], str) for row in cases)
policies = {path.stem: path.read_text().strip() for path in sorted(Path('policy').glob('*.txt'))}
results = [{'ticket': case['ticket'], 'expected': case['queue'],
            'actual': policies.get(case['ticket']) or 'general'} for case in cases]
with Path('observations.jsonl').open('a') as log:
    log.write(json.dumps({'case_hash': hashlib.sha256(raw_cases).hexdigest(),
                          'policies': policies, 'results': results}) + '\n')
print(json.dumps(results))
raise SystemExit(any(row['actual'] != row['expected'] for row in results))
