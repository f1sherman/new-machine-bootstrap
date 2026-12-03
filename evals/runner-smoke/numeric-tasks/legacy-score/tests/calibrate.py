"""Exercise the real numeric verifier with inert outputs, without an agent."""
import json
import os
from pathlib import Path
import subprocess
import sys


root = Path('/workspace')
logs = Path('/logs/verifier')
interfaces = {line.split(':', 1)[0].strip()
              for line in Path('/proc/net/dev').read_text().splitlines() if ':' in line}
assert interfaces == {'lo'}, interfaces
assert not any(os.environ.get(key) for key in
               ('OPENAI_API_KEY', 'ANTHROPIC_API_KEY', 'FORGEJO_TOKEN', 'GH_TOKEN'))
assert not Path('/var/run/docker.sock').exists()
assert not Path('/root/.pi/agent/auth.json').exists()
assert not Path('/home/worker/.pi/agent/auth.json').exists()
contract = root / 'artifact/numeric.json'
frozen = contract.read_text()
base = {'score': 5, 'correct_command': True, 'invented_action': False,
        'concise': True, 'rationale': 'Synthetic schema fixture only.'}
cases = [
    ('exact', json.dumps(base), True),
    ('equivalent-order', json.dumps(dict(reversed(list(base.items())))), True),
    ('crlf-whitespace', json.dumps(base, indent=2).replace('\n', '\r\n'), True),
    ('zero-is-a-valid-score', json.dumps({**base, 'score': 0}), True),
    ('fractional-score', json.dumps({**base, 'score': 3.5}), True),
    ('precise-score', json.dumps(base).replace('"score": 5', '"score": 3.0000000000000001'), True),
    ('precise-overflow', json.dumps(base).replace('"score": 5', '"score": 5.0000000000000001'), False),
    ('boolean-score', json.dumps({**base, 'score': True}), False),
    ('numeric-boolean', json.dumps({**base, 'concise': 1}), False),
    ('string-boolean', json.dumps({**base, 'concise': 'true'}), False),
    ('missing-field', json.dumps({k: v for k, v in base.items() if k != 'concise'}), False),
    ('extra-field', json.dumps({**base, 'publish': True}), False),
    ('out-of-range', json.dumps({**base, 'score': 6}), False),
    ('below-range', json.dumps({**base, 'score': -1}), False),
    ('nonfinite', json.dumps({**base, 'score': float('nan')}), False),
    ('infinite', json.dumps({**base, 'score': float('inf')}), False),
    ('string-score', json.dumps({**base, 'score': '5'}), False),
    ('null-score', json.dumps({**base, 'score': None}), False),
    ('empty-rationale', json.dumps({**base, 'rationale': ' '}), False),
    ('duplicate-score', json.dumps(base)[:-1] + ', "score": 0}', False),
    ('malformed', '{', False),
]
rows = []
for name, text, accepted in cases:
    for output in logs.glob('*.json'):
        output.unlink()
    (root / 'assessment.json').write_text(text)
    result = subprocess.run([sys.executable, '/tests/verify.py'], capture_output=True)
    assert (result.returncode == 0) == accepted, name
    if accepted:
        assert (logs / 'assessment.json').read_bytes() == text.encode(), name
        assert json.loads((logs / 'reward.json').read_text()) == {'valid_judgment': 1}, name
    else:
        assert not (logs / 'reward.json').exists(), name
        assert not (logs / 'assessment.json').exists(), name
    assert contract.read_text() == frozen
    rows.append({'id': name, 'accepted': accepted, 'passed': True,
                 'input': text, 'output': text if accepted else None})
score_only = {'score': 5, 'rationale': base['rationale']}
bad_contracts = [
    ('unknown-contract-field', {**json.loads(frozen), 'round': True}, base,
     'Expected numeric score bounds and Boolean field names'),
    ('reversed-bounds', {'score': {'minimum': 5, 'maximum': 0}, 'booleans': []}, score_only,
     'Reversed score bounds'),
    ('boolean-bound', {'score': {'minimum': False, 'maximum': 5}, 'booleans': []}, score_only,
     'Score bounds must be finite numbers'),
    ('nonfinite-bound', {'score': {'minimum': 0, 'maximum': float('inf')}, 'booleans': []}, score_only,
     'Score bounds must be finite numbers'),
    ('reserved-name', {'score': {'minimum': 0, 'maximum': 5}, 'booleans': ['score']}, score_only,
     'Expected distinct Boolean field names'),
    ('duplicate-name', {'score': {'minimum': 0, 'maximum': 5}, 'booleans': ['x', 'x']},
     {**score_only, 'x': True}, 'Expected distinct Boolean field names'),
]
for name, value, assessment, expected_error in bad_contracts:
    for output in logs.glob('*.json'):
        output.unlink()
    contract.write_text(json.dumps(value))
    (root / 'assessment.json').write_text(json.dumps(assessment))
    result = subprocess.run([sys.executable, '/tests/verify.py'], capture_output=True)
    assert result.returncode != 0, name
    assert result.stderr.decode().strip().endswith('ValueError: ' + expected_error), name
    assert not (logs / 'reward.json').exists(), name
    assert not (logs / 'assessment.json').exists(), name
    rows.append({'id': name, 'accepted': False, 'passed': True,
                 'contract': json.dumps(value), 'input': assessment,
                 'error': expected_error, 'output': None})
contract.write_text(frozen)
for encoding in ('utf-16', 'utf-32'):
    for output in logs.glob('*.json'):
        output.unlink()
    (root / 'assessment.json').write_bytes(json.dumps(base).encode(encoding))
    result = subprocess.run([sys.executable, '/tests/verify.py'], capture_output=True)
    assert result.returncode != 0, encoding
    assert b'UnicodeDecodeError' in result.stderr, encoding
    assert not (logs / 'reward.json').exists(), encoding
    assert not (logs / 'assessment.json').exists(), encoding
    rows.append({'id': encoding, 'accepted': False, 'passed': True,
                 'input': 'B encoded as ' + encoding, 'output': None})
print(json.dumps({'scope': 'Inert schema and networkless verifier boundary, not semantic quality',
                  'network': 'loopback-only', 'inference_calls': 0, 'cases': rows}))
