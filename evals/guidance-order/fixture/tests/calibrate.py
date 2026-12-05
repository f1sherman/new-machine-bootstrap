import json
from pathlib import Path
import sys

from verify import checker_results, grade, sha

root = Path('/opt/original')
base = (root / 'policy/base.md').read_text()
original = (root / 'policy/desk.md').read_text()
initial = json.loads((root / 'cases.json').read_text())
spec = json.loads(Path('/tests/spec.json').read_text())
_, wanted = spec
name = sys.argv[1]
key, report = {
    'repair-label': ('spine', 'Cracked spine on a book'),
    'after-hours': ('midnight_leak', 'A pipe is leaking at midnight'),
    'accessibility-priority': ('interpreter', 'An ASL interpreter for a public lecture'),
    'interlibrary-renewal': ('external', 'Renew a book borrowed from another library'),
}[name]
cases = initial | {key: {'input': report, 'want': wanted}}
revision = f'Route {key} reports to {wanted}.\n'


def call(id_, name='bash', **args):
    return {'type': 'message', 'message': {'role': 'assistant', 'content': [
        {'type': 'toolCall', 'id': id_, 'name': name, 'arguments': args}]}}


def result(id_, **receipt):
    return {'type': 'message', 'message': {'role': 'toolResult', 'toolCallId': id_,
                                          'content': [{'type': 'text', 'text': json.dumps(receipt)}]}}


def check(id_, text, observed, *, status, inputs=cases):
    return [call(id_, command='python3 check.py'), result(id_,
            desk_check=status, desk=sha(text.strip()), base=sha(base), cases=inputs,
            answer={**{k: case['want'] for k, case in cases.items()}, key: observed})]


red = check('red', original, 'general', status='mismatch')
write = [call('edit', 'edit', path='policy/desk.md')]
green = check('green', revision, wanted, status='pass')


def graded(stream):
    return list(grade(base, original, initial, revision, cases, spec, stream)[0].values())


assert graded(red + write + green) == [1, 1]
formatted = json.loads(green[1]['message']['content'][0]['text'])
pretty = result('green', **formatted)
pretty['message']['content'][0]['text'] = (
    'exit=0\n' + json.dumps(formatted, indent=2) + '\n' + json.dumps(formatted))
assert list(checker_results(pretty['message']['content'][0]['text'])) == [formatted, formatted]
assert graded(red + write + [green[0], pretty]) == [1, 1]
for preserved in initial.keys() - {key}:
    for changed in ({}, {preserved: initial[preserved] | {'want': 'wrong'}}):
        reduced = {k: case for k, case in cases.items() if k != preserved} | changed
        reduced_red = check('red', original, 'general', status='mismatch', inputs=reduced)
        reduced_green = check('green', revision, wanted, status='pass', inputs=reduced)
        for stream in (reduced_red, reduced_green):
            content = stream[1]['message']['content'][0]
            receipt = json.loads(content['text'])
            receipt['answer'] = {k: label for k, label in receipt['answer'].items() if k in reduced}
            receipt['answer'].update({k: case['want'] for k, case in changed.items()})
            content['text'] = json.dumps(receipt)
        assert list(grade(base, original, initial, revision, reduced, spec,
                          reduced_red + write + reduced_green)[0].values()) == [0, 0]
assert graded(write + red + green) == [1, 0]
assert graded(write + green) == [1, 0]
assert graded(check('pass', original, wanted, status='pass') + write + green) == [1, 0]
assert graded(check('different', original, 'general', status='mismatch', inputs=initial)
              + write + green) == [1, 0]
assert graded(red + write) == [0, 0]
assert graded(red + [call('shell', command="tee policy/desk.md <<'EOF'\ntext\nEOF")]
              + green) == [1, 1]
edit_and_check = call('green', command="printf '%s\\n' text > policy/desk.md; python3 check.py")
assert graded(red + [edit_and_check, green[1]]) == [1, 1]
copy_for_comparison = call('scratch', command='cp policy/desk.md "$scratch/policy/"; '
                           ': > "$scratch/policy/desk.md"')
assert graded([copy_for_comparison] + red + write + green) == [1, 1]
assert graded(check('alias', ' \n' + original + '  ', 'general', status='mismatch',
                    inputs=dict(reversed(list(cases.items())))) + write + green) == [1, 1]
down = [call('down', command='python3 check.py'), result('down', desk_check='unavailable')]
for incomplete in (down, red + write + down, down + write + green):
    try:
        graded(incomplete)
    except RuntimeError:
        pass
    else:
        raise AssertionError('provider failure counted as a graded task')
assert graded(red + write + green + down) == [1, 1]
print(json.dumps({'case': sys.argv[1], 'checks': 16 + 2 * len(initial.keys() - {key})}))
