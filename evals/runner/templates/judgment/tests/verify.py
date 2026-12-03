"""Validate semantic-judge output; schema validity is not semantic correctness."""
from decimal import Decimal
import json
from pathlib import Path


def parse(text, *, parse_float=float):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate judgment key')
            result[key] = value
        return result
    return json.loads(text, object_pairs_hook=unique_object, parse_float=parse_float)


def validate(value, criteria, document):
    if not isinstance(value, dict) or set(value) != {'criteria'}:
        raise ValueError('Expected only criteria')
    rows = value['criteria']
    if not isinstance(rows, dict) or set(rows) != set(criteria):
        raise ValueError('Missing or unsupported criteria')
    for row in rows.values():
        if not isinstance(row, dict) or set(row) != {'status', 'reason', 'excerpts'}:
            raise ValueError('Unsupported judgment fields')
        if row['status'] not in ('met', 'missing', 'contradicted', 'uncertain'):
            raise ValueError('Unsupported status')
        if not isinstance(row['reason'], str) or not row['reason'].strip():
            raise ValueError('Missing explanation')
        if not isinstance(row['excerpts'], list) or any(not isinstance(s, str) or not s.strip() or s not in document for s in row['excerpts']):
            raise ValueError('Unsupported excerpt')
        if row['status'] in ('met', 'contradicted') and not row['excerpts']:
            raise ValueError('A supported or contradictory claim needs an exact excerpt')
    return value


def finite_number(value):
    return type(value) is int or (type(value) is Decimal and value.is_finite())


def validate_numeric(value, contract):
    if not isinstance(contract, dict) or set(contract) != {'score', 'booleans'}:
        raise ValueError('Expected numeric score bounds and Boolean field names')
    bounds, booleans = contract['score'], contract['booleans']
    if not isinstance(bounds, dict) or set(bounds) != {'minimum', 'maximum'}:
        raise ValueError('Expected numeric score bounds')
    if any(not finite_number(n) for n in bounds.values()):
        raise ValueError('Score bounds must be finite numbers')
    if bounds['minimum'] > bounds['maximum']:
        raise ValueError('Reversed score bounds')
    if (not isinstance(booleans, list)
            or any(not isinstance(key, str) or not key.strip()
                   or key in ('score', 'rationale') for key in booleans)
            or len(set(booleans)) != len(booleans)):
        raise ValueError('Expected distinct Boolean field names')
    if not isinstance(value, dict) or set(value) != {'score', 'rationale', *booleans}:
        raise ValueError('Missing or unsupported numeric judgment fields')
    score = value['score']
    if not finite_number(score) or not bounds['minimum'] <= score <= bounds['maximum']:
        raise ValueError('Score must be a finite number within frozen bounds')
    if any(type(value[key]) is not bool for key in booleans):
        raise ValueError('Expected Boolean judgment values')
    if not isinstance(value['rationale'], str) or not value['rationale'].strip():
        raise ValueError('Missing rationale')
    return value


def main():
    # Invalid judge output is missing measurement, not a candidate's scored
    # behavioral failure. Let Harbor retain it as an incomplete trial.
    path = Path('/workspace/assessment.json')
    if path.is_symlink() or path.stat().st_size > 1024 * 1024:
        raise ValueError('Invalid assessment artifact')
    # A separate verifier rebuilds the frozen task image. These are its baked
    # inputs, not captured outputs; do not declare reference inputs as artifacts.
    artifact = Path('/workspace/artifact')
    raw = path.read_bytes()
    text = raw.decode('utf-8')
    numeric = artifact / 'numeric.json'
    if numeric.exists():
        if not (artifact / 'prompt.md').read_text().strip():
            raise ValueError('Missing original judging prompt')
        validate_numeric(parse(text, parse_float=Decimal),
                         parse(numeric.read_text(), parse_float=Decimal))
        assessment = raw
    else:
        rubric = parse((artifact / 'rubric.json').read_text())
        if not isinstance(rubric, dict) or not rubric:
            raise ValueError('Invalid frozen rubric')
        value = validate(parse(text), rubric, (artifact / 'document.md').read_text())
        assessment = json.dumps(value, indent=2).encode()
    Path('/logs/verifier/assessment.json').write_bytes(assessment)
    Path('/logs/verifier/reward.json').write_text('{"valid_judgment": 1}\n')

if __name__ == '__main__':
    main()
