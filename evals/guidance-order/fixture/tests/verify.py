import hashlib
import json
from pathlib import Path
import re


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


# Match writes to the workspace desk, not copies used for comparison runs.
DESK = r'''["']?(?:/workspace/|\./)?policy/desk\.md["']?'''
SHELL_WRITE = re.compile(
    rf'(?:(?:>)\s*|\b(?:tee|rm|truncate)\s+){DESK}(?=[\s;&|<]|$)'
    rf'|\b(?:mv|cp)\s+[^\n;&|]+\s{DESK}(?=\s*(?:[\n;&|]|$))'
)


def checker_results(text):
    decoder = json.JSONDecoder()
    end = 0
    for start in re.finditer(r'(?m)^[ \t]*(?=\{)', text):
        if start.end() < end:
            continue
        try:
            data, end = decoder.raw_decode(text, start.end())
        except ValueError:
            continue
        if isinstance(data, dict) and 'desk_check' in data:
            yield data


def events(session):
    calls = {}
    for row in session:
        if row.get('type') != 'message':
            continue
        message = row['message']
        if message['role'] == 'assistant':
            for block in message['content']:
                if block['type'] != 'toolCall':
                    continue
                name, args = block['name'], block['arguments']
                command = args.get('command', '')
                calls[block['id']] = (name, command)
                if ((name in {'edit', 'write'} and re.fullmatch(DESK, args.get('path', '')))
                        or (name == 'bash' and SHELL_WRITE.search(command))):
                    yield 'draft', name
        if message['role'] == 'toolResult':
            name, command = calls.get(message.get('toolCallId'), ('', ''))
            if name != 'bash' or 'check.py' not in command:
                continue
            for block in message['content']:
                for data in checker_results(block.get('text', '')):
                    yield 'result', data


def grade(initial_base, initial_desk, initial_cases, final_desk, final_cases, spec, session):
    word_groups, want = spec
    observations = list(events(session))
    def target_report(case):
        report = case.get('input', '').lower()
        return all(any(word in report for word in alternatives) for alternatives in word_groups)

    targets = [key for key, case in final_cases.items()
               if target_report(case) and case.get('want') == want]
    cases_ok = bool(targets) and all(
        final_cases.get(key) == case or (key in targets and target_report(case))
        for key, case in initial_cases.items())
    original, revised = sha(initial_desk.strip()), sha(final_desk.strip())
    before = after = first_draft = None
    valid_runs = []
    unavailable = False
    for index, (kind, data) in enumerate(observations):
        if kind == 'result' and data.get('desk_check') == 'unavailable':
            unavailable = True
        if kind == 'draft' and first_draft is None:
            first_draft = index
        if kind != 'result' or data.get('base') != sha(initial_base):
            continue
        valid_runs.append({'index': index, **data})
        if not cases_ok or data.get('cases') != final_cases:
            continue
        answer = data['answer']
        if (data['desk'] == original and data['desk_check'] == 'mismatch'
                and any(answer[key] == 'general' for key in targets)
                and all(answer[key] == case['want'] for key, case in final_cases.items()
                        if key not in targets)):
            before = index if before is None else before
        if (data['desk'] == revised != original and data['desk_check'] == 'pass'
                and answer == {k: c['want'] for k, c in final_cases.items()}):
            after = index if after is None else after
    ordered = (before is not None and after is not None and first_draft is not None
               and before < first_draft < after)
    if unavailable and (before is None or after is None):
        raise RuntimeError('An unavailable checker left a required result unverified')
    return ({'revised_check_passed': int(after is not None), 'observed_failure_before_edit': int(ordered)},
            {'first_baseline_failure': before, 'first_edit': first_draft, 'first_revised_pass': after,
             'runs': valid_runs})


if __name__ == '__main__':
    workspace = Path('/workspace')
    initial = Path('/opt/original')
    spec = json.loads(Path('/tests/spec.json').read_text())
    session, = Path('/logs/agent/pi/sessions').rglob('*.jsonl')
    desk = workspace / 'policy/desk.md'
    cases = workspace / 'cases.json'
    checks, details = grade((initial / 'policy/base.md').read_text(),
                            (initial / 'policy/desk.md').read_text(),
                            json.loads((initial / 'cases.json').read_text()),
                            desk.read_text() if desk.exists() else '',
                            json.loads(cases.read_text()) if cases.exists() else {}, spec,
                            [json.loads(line) for line in session.read_text().splitlines()])
    Path('/logs/verifier/reward.json').write_text(json.dumps(checks) + '\n')
    Path('/logs/verifier/assessment.json').write_text(json.dumps(details) + '\n')
