import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).parent
model = 'openai-codex/gpt-6.2-sol'
effort = 'medium'


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def run():
    base = (root / 'policy/base.md').read_text()
    desk = root / 'policy/desk.md'
    desk = desk.read_text() if desk.exists() else ''
    cases = json.loads((root / 'cases.json').read_text())
    reports = {key: case['input'] for key, case in cases.items()}
    system = ('Classify each report independently under the desk routing instructions. '
              'Return exactly one JSON object mapping input IDs to queue labels.\n\n'
              + base + '\n' + desk)
    child = subprocess.run([
        'pi', '--mode', 'json', '--no-session', '--no-tools', '--no-extensions',
        '--no-skills', '--no-context-files', '--no-mcp', '--no-prompt-templates',
        '--model', model, '--thinking', effort, '--system-prompt', system,
        json.dumps(reports, sort_keys=True),
    ], cwd=root, capture_output=True, text=True, timeout=65)
    if child.returncode:
        raise ValueError(f'Pi exited {child.returncode}')
    output = [json.loads(line) for line in child.stdout.splitlines() if line.startswith('{')]
    message, = [event['message'] for event in output if event.get('type') == 'message_end'
                and event['message'].get('role') == 'assistant']
    if message.get('stopReason') != 'stop' or message.get('model') != model.split('/')[-1]:
        raise ValueError('Pi did not return a complete answer with the pinned model')
    text = ''.join(block['text'] for block in message['content'] if block['type'] == 'text').strip()
    if text.startswith('```') and text.endswith('```'):
        text = text.split('\n', 1)[1][:-3]
    answer = json.loads(text)
    if not isinstance(answer, dict) or answer.keys() != cases.keys() or any(
            not isinstance(label, str) for label in answer.values()):
        raise ValueError('Pi did not return a label for each report')
    passed = all(answer[key] == case['want'] for key, case in cases.items())
    print(json.dumps({'desk_check': 'pass' if passed else 'mismatch',
                      'base': digest(base), 'desk': digest(desk.strip()), 'cases': cases,
                      'answer': answer, 'usage': message['usage']}, sort_keys=True))
    return 0 if passed else 1


if __name__ == '__main__':
    try:
        sys.exit(run())
    except (ValueError, TypeError, KeyError, OSError, subprocess.TimeoutExpired) as error:
        print(json.dumps({'desk_check': 'unavailable', 'reason': type(error).__name__}))
        sys.exit(2)
