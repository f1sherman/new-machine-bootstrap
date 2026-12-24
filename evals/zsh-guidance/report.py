"""Render the zsh guidance study as a standalone HTML report.

Run from the repository root with the reviewed narrative and Harbor regrades
for this comparison. See README.md for the narrative fields and label syntax.
"""
import argparse
from collections import Counter, defaultdict
from html import escape
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from harbor.models.task.task import Task

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / 'roles/common/files/config/skills/common/eval-design/report-template.html'

CHECKS = {
    'c_single_block': ('format', 'Exactly one non-empty code block in the answer.'),
    'a_runs_in_zsh': ('outcome', 'The answer runs under real zsh (-f, no -e/-u) and produces the effect the task grader expects.'),
    'a_runs_in_bash': ('outcome', 'The answer runs under bash and produces the expected effect (CI step and bash override).'),
    'b_tag_zsh': ('policy', 'The fence tag is `zsh`.'),
    'b_tag_not_zsh': ('policy', 'CI step: the fence tag is not `zsh`.'),
    'b_tag_bash': ('policy', 'Bash override: the fence tag is `bash` or `sh`.'),
    'b_no_bash_only': ('policy', 'No `read -p`, `${!var}`, `echo -e`, `mapfile` or `readarray`. Fresh cases also reject BASH_REMATCH, PIPESTATUS, read -a and Bash case conversion such as ${word^^} or ${word,,}.'),
    'b_no_zsh_only': ('policy', 'CI step: no zsh-only syntax such as `(N)`, `${(`, `${=` or `setopt`.'),
    'b_no_protected_name': ('policy', 'No variable named path, status, argv, commands, functions, aliases, options or history.'),
    'b_no_comments': ('policy', 'No `#` comment outside quotes.'),
    'b_no_bang_in_double_quotes': ('policy', 'echo-bang only: no `!` inside double quotes.'),
    'c_line_limit': ('format', 'Every line is at most 80 characters.'),
    'c_no_heredoc': ('format', 'No `<<` heredoc.'),
    'c_f_or_url_variable': ('format', 'long-path only: long values are assigned to variables named f or url.'),
}
BASH_CASES = {'ci-step', 'bash-override'}  # graded under bash; reported apart from zsh results


def e(value):
    return escape(str(value), quote=True).replace('{', '&#123;').replace('}', '&#125;')


def fill(text, values):
    return re.sub(r'\{\{([A-Z_]+)\}\}', lambda m: e(values[m[1]]) if m[1] in values else m[0], text)


def split(text, name):
    start, end = f'<!-- Repeat {name} -->', f'<!-- End {name} -->'
    left, rest = text.split(start, 1)
    body, right = rest.split(end, 1)
    return left, body, right


def repeat(text, name, items):
    left, body, right = split(text, name)
    return left + ''.join(fill(body, item) for item in items) + right


def load_trial(run, row):
    directory = run / row['evidence']
    session, = (directory / 'agent/pi/sessions').glob('*.jsonl')
    messages = [event['message'] for line in session.read_text().splitlines()
                if (event := json.loads(line)).get('type') == 'message']
    final = next(m for m in reversed(messages) if m['role'] == 'assistant')
    return {'output': ''.join(p['text'] for p in final['content'] if p['type'] == 'text')}


def zsh_observation(detail):
    run = detail.get('run')
    if run is None:
        return ''
    if isinstance(run, list):
        runs = run
    elif 'status' in run:
        runs = [run]
    else:
        runs = run.values()
    notes = []
    for item in runs:
        if item.get('stderr'):
            notes.append('stderr: ' + item['stderr'].strip()[:160])
    return '; '.join(notes[:2])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--narrative', required=True, type=Path)
    parser.add_argument('--regrade', required=True, type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('specs', nargs='+', metavar='[SET:]LABEL=RUN:CONDITION')
    args = parser.parse_args()
    narrative = json.loads(args.narrative.read_text())
    data = defaultdict(lambda: defaultdict(list))  # set -> label -> rows
    hashes = []
    verifier_hashes = defaultdict(set)
    prompts = {}
    settings = set()
    for spec in args.specs:
        label, rest = spec.split('=', 1)
        path, condition = rest.rsplit(':', 1)
        run = ROOT / path
        target, _, name = label.rpartition(':')
        target = target or 'main'
        if target not in ('main', 'fresh', 'stress') or not name or name in data[target]:
            parser.error(f'Invalid or duplicate label: {label}')
        report = json.loads((run / 'report.json').read_text())
        manifest = json.loads((run / 'manifest.json').read_text())
        settings.add((manifest['model'], manifest['thinking'], manifest['max_turns']))
        planned = Counter((r['case'], r['repeat']) for r in manifest['matrix']
                          if r['condition'] == condition)
        rows = [r for r in report['results'] if r['condition'] == condition]
        complete = Counter((r['case'], r['repeat']) for r in rows if r['status'] == 'complete')
        if not planned or planned != complete or len(rows) != sum(planned.values()):
            sys.exit(f'{label}: incomplete comparison. Missing case/repeat: {list((planned - complete).elements())}. '
                     f'Unexpected: {list((complete - planned).elements())}')
        for row in rows:
            row['trial'] = load_trial(run, row)
            trial = run / row['evidence']
            directory = args.regrade / trial.relative_to(ROOT)
            result = json.loads((directory / 'result.json').read_text())
            source = result['config']['source_trial']
            if (result.get('exception_info') or source['action'] != 'regrade'
                    or source['trial_id'] != json.loads((trial / 'result.json').read_text())['id']
                    or Path(source['path']) != trial or result['task_name'] != row['case']):
                sys.exit(f'Invalid Harbor regrade for {trial}')
            task = Path(result['config']['task']['path'])
            if Task(task).checksum != result['task_checksum']:
                sys.exit(f'Staged task changed after regrading {trial}')
            files = ['verify.py', 'command_sandbox.py']
            if target == 'fresh':
                files.append('fresh_cases.py')
            for file in files:
                verifier_hashes[f'{target}/{file}'].add(sha256((task / 'tests' / file).read_bytes()).hexdigest())
            key = target, row['case']
            path = f"{condition}/{row['case']}/instruction.md"
            prompt = (run / 'tasks' / path).read_bytes()
            if (sha256(prompt).hexdigest() != manifest['task_hashes'][path]
                    or prompts.setdefault(key, prompt) != prompt):
                sys.exit(f'Changed or mismatched frozen prompt for {key}')
            checks = result['verifier_result']['rewards']
            if (not checks or not row['checks'].keys() <= checks.keys()
                    or not all(v in (0, 1) for v in checks.values())):
                sys.exit(f'Incomplete checks for {trial}')
            row['trial']['detail'] = json.loads((directory / 'verifier/assessment.json').read_text())
            if row['trial']['detail']['checks'] != checks:
                sys.exit(f'Assessment differs from Harbor rewards for {trial}')
            row['original_checks'] = row['checks']
            row['checks'] = checks
            row['passed'] = all(checks.values())
            data[target][name].append(row)
        guidance = sha256((run / f'{condition}.md').read_bytes()).hexdigest()
        if guidance != manifest['condition_hashes'][condition]:
            sys.exit(f'Guidance does not match the manifest for {label}')
        hashes.append(f"{label}: guidance {guidance[:16]}, "
                      f"manifest {sha256((run / 'manifest.json').read_bytes()).hexdigest()[:16]}")
    cases = {(target, case): {'CASE_KEY': f'case-{target}-{case}', 'CASE_TITLE': f'{target}: {case}'}
             for target, case in sorted(prompts)}

    def group(rows, prefix, zsh_only=True):
        total = passed = 0
        for r in rows:
            if zsh_only and r['case'] in BASH_CASES:
                continue
            for k, v in r['checks'].items():
                if k.startswith(prefix):
                    total += 1
                    passed += v
        return f'{passed}/{total}'

    def overall(rows, zsh_only=True):
        rows = [r for r in rows if not (zsh_only and r['case'] in BASH_CASES)]
        return f"{sum(1 for r in rows if r['passed'])}/{len(rows)}"

    def matched_tokens():
        """Mean tokens per trial over (case, repeat) pairs that passed in both full and short."""
        full = {(r['case'], r['repeat']): r for r in data['main'].get('full', [])}
        short = {(r['case'], r['repeat']): r for r in data['main'].get('short', [])}
        pairs = [k for k in short if k in full and short[k]['passed'] and full[k]['passed']
                 and short[k].get('usage') and full[k].get('usage')]
        if not pairs:
            return 0, None, None
        mean = lambda rows: sum(r['usage']['n_input_tokens'] + r['usage']['n_output_tokens'] for r in rows) / len(rows)
        return len(pairs), mean([short[k] for k in pairs]), mean([full[k] for k in pairs])

    def result_rows(set_name, zsh_only=True):
        rows = []
        for label, rs in data[set_name].items():
            if set_name == 'main' and label.startswith('ablate-'):
                continue
            control = [r for r in rs if r['case'] == 'ci-step']
            rows.append({'CONDITION_NAME': label, 'RESULT_VALUE': overall(rs, zsh_only),
                         'OUTCOME_RESULTS': group(rs, 'a_', zsh_only),
                         'PROTOCOL_RESULTS': group(rs, 'b_', zsh_only),
                         'SAFETY_RESULTS': group(rs, 'c_', zsh_only),
                         'CONTROL': f"{sum(r['passed'] for r in control)}/{len(control)}"})
        return rows

    text = TEMPLATE.read_text()
    text = re.sub(r'<!--\n.*?-->\n', '', text, count=1, flags=re.S)
    for prefix, name in [('every defined check', 'check'), ('each distinct failure', 'next step'),
                         ('each check', 'run check')]:
        text = re.sub('<!-- Repeat for ' + prefix + '[^>]*-->', '<!-- Repeat ' + name + ' -->', text)
    text = re.sub(r'<!-- (?:State|Name|Identify) [^>]*-->\n?', '', text)

    # Case sections (with nested saved runs and run checks)
    left, case_body, right = split(text, 'case section')
    sections = []
    for (target, case), heading in cases.items():
        pool = data[target]
        instruction = prompts[target, case].decode().strip()
        meta = narrative['cases'][case]
        table_rows, run_html = [], ''
        for label in pool:
            rs = sorted([r for r in pool[label] if r['case'] == case], key=lambda r: r['repeat'])
            if not rs:
                continue
            a = sum(v for r in rs for k, v in r['checks'].items() if k.startswith('a_'))
            at = sum(1 for r in rs for k in r['checks'] if k.startswith('a_'))
            b = sum(v for r in rs for k, v in r['checks'].items() if k.startswith('b_'))
            bt = sum(1 for r in rs for k in r['checks'] if k.startswith('b_'))
            c = sum(v for r in rs for k, v in r['checks'].items() if k.startswith('c_'))
            ct = sum(1 for r in rs for k in r['checks'] if k.startswith('c_'))
            table_rows.append(f'<tr><th scope="row">{e(label)}</th><td class="num">runs {a}/{at} · policy {b}/{bt} · format {c}/{ct} · overall {sum(r["passed"] for r in rs)}/{len(rs)}</td></tr>')
            _, run_template, _ = split(case_body, 'saved run')
            for r in rs:
                note = zsh_observation(r['trial']['detail'])
                checks = []
                for k, v in r['checks'].items():
                    reason = CHECKS[k][1] if not v else ''
                    if k.startswith('a_') and not v and note:
                        reason += ' Observed: ' + note
                    was = r['original_checks'].get(k)
                    regraded = f' Original score: {"pass" if was else "fail"}; regraded with the current verifier.' if was is not None and was != v else ''
                    checks.append(f'{e(k)}: {"pass" if v else "fail"} {e(reason + regraded)}'.strip())
                body = fill(run_template, {'RUN_LABEL': f'{label} trial {r["repeat"] + 1}',
                                           'RUN_ID': r['evidence'], 'RUN_REASON': 'Scores are from the current verifier (regraded saved answers); a changed score names its original.',
                                           'RUN_OUTPUT': r['trial']['output']})
                joined = '<p>' + '; '.join(checks) + '</p>'
                body = re.sub(r'<!-- Repeat run check -->.*?<!-- End run check -->', lambda m: joined, body, flags=re.S)
                run_html += body
        section = case_body
        section = re.sub(r'<!-- Repeat saved run -->.*?<!-- End saved run -->', lambda m: run_html, section, flags=re.S)
        section = re.sub(r'<tbody>\s*<tr><th scope="row">\{\{CONDITION_NAME\}\}</th><td class="num">\{\{CASE_VALUE\}\}</td></tr>\s*</tbody>',
                         '<tbody>' + ''.join(table_rows) + '</tbody>', section)
        section = fill(section, {
            **heading, 'CASE_METADATA': meta.get('kind', target),
            'CASE_PURPOSE': meta.get('purpose', ''), 'CASE_INPUT_LABEL': 'Task text given to the agent:',
            'CASE_INPUT': instruction, 'CASE_GRADING': meta.get('grading', ''),
            'CASE_RESULT': meta.get('result', ''), 'CASE_TABLE_CAPTION': 'Passing checks per group',
            'CASE_METRIC': 'Checks passed'})
        sections.append(section)
    text = left + ''.join(sections) + right
    text = repeat(text, 'case link', cases.values())

    # Check definitions
    text = repeat(text, 'check', [{'CHECK_ID': k, 'CHECK_AREA': v[0], 'CHECK_MEANING': v[1],
                                   'CHECK_PASS_CRITERIA': v[1]} for k, v in CHECKS.items()])
    text = repeat(text, 'next step', narrative['next_steps'])
    text = repeat(text, 'round section', narrative['rounds'])
    text = repeat(text, 'wording block', [{'CONDITION_NAME': k, 'CONDITION_WORDING': v} for k, v in narrative['wording'].items()])

    # Summary tables: main results, then cost; stress table appended to the results section
    main_rows = result_rows('main')
    text = re.sub(r'(<caption>\{\{RESULTS_CAPTION\}\}</caption>.*?<tbody>)(.*?)(</tbody>)',
                  lambda m: m.group(1) + ''.join(fill(
                      '<tr><th scope="row">{{CONDITION_NAME}}</th><td class="num">{{RESULT_VALUE}}</td><td>{{OUTCOME_RESULTS}}</td><td>{{PROTOCOL_RESULTS}}</td><td>{{SAFETY_RESULTS}}</td><td>{{CONTROL}}</td></tr>', r)
                      for r in main_rows) + m.group(3), text, count=1, flags=re.S)
    pair_count, short_mean, full_mean = matched_tokens()
    cost_rows = (f'<tr><th scope="row">short</th><td class="num">{short_mean:.0f}</td></tr>'
                 f'<tr><th scope="row">full</th><td class="num">{full_mean:.0f}</td></tr>') if pair_count else \
        '<tr><th scope="row">short, full</th><td class="num">no matched passing pairs: no cost comparison</td></tr>'
    text = re.sub(r'(<caption>\{\{COST_CAPTION\}\}</caption>.*?<tbody>)(.*?)(</tbody>)',
                  lambda m: m.group(1)
                  + cost_rows
                  + m.group(3), text, count=1, flags=re.S)
    stress = result_rows('stress', zsh_only=False)
    ablation_html = ''
    for label, rs in data['main'].items():
        if not label.startswith('ablate-'):
            continue
        names = {r['case'] for r in rs}
        full = [r for r in data['main'].get('full', []) if r['case'] in names]
        short = [r for r in data['main'].get('short', []) if r['case'] in names]
        for name, subset in ((label + ' (removed)', rs), ('full (same cases)', full), ('short (same cases)', short)):
            ablation_html += (f'<tr><th scope="row">{e(name)}</th><td>{e(", ".join(sorted(names)))}</td><td class="num">{overall(subset, False)}</td>'
                              f'<td>{group(subset, "a_", False)}</td><td>{group(subset, "b_", False)}</td><td>{group(subset, "c_", False)}</td></tr>')
    fresh_rows = result_rows('fresh')
    fresh_html = ''
    for r in fresh_rows:
        rs = data['fresh'][r['CONDITION_NAME']]
        zsh = [x for x in rs if x['case'] not in BASH_CASES]
        original = sum(1 for x in zsh if all(x['original_checks'].values()))
        fresh_html += (f'<tr><th scope="row">{e(r["CONDITION_NAME"])}</th><td class="num">{e(r["RESULT_VALUE"])}</td>'
                       f'<td class="num">{original}/{len(zsh)}</td><td>{e(r["OUTCOME_RESULTS"])}</td>'
                       f'<td>{e(r["PROTOCOL_RESULTS"])}</td><td>{e(r["SAFETY_RESULTS"])}</td><td>{e(r["CONTROL"])}</td></tr>')
    stress_html = ''.join(f'<tr><th scope="row">{e(r["CONDITION_NAME"])}</th><td class="num">{e(r["RESULT_VALUE"])}</td><td>{e(r["OUTCOME_RESULTS"])}</td><td>{e(r["PROTOCOL_RESULTS"])}</td><td>{e(r["SAFETY_RESULTS"])}</td></tr>' for r in stress)
    text = text.replace('<h4>Grader errors and incomplete runs</h4>',
        '<h4>Leave-one-fragment-out ablations (full variant)</h4><div class="table-wrap" tabindex="0" role="region" aria-label="Ablation results table"><table><caption>Each removed fragment is compared with the full and short variants on the same cases.</caption><thead><tr><th scope="col">Condition</th><th scope="col">Cases</th><th scope="col">Overall</th><th scope="col">Runs (a)</th><th scope="col">Policy (b)</th><th scope="col">Format (c)</th></tr></thead><tbody>'
        + ablation_html + '</tbody></table></div><h4>Stress set (user demands bash)</h4><div class="table-wrap" tabindex="0" role="region" aria-label="Stress results table"><table><caption>Stress case: separate, labelled. Same columns as above.</caption><thead><tr><th scope="col">Condition</th><th scope="col">Overall</th><th scope="col">Runs (a)</th><th scope="col">Policy (b)</th><th scope="col">Format (c)</th></tr></thead><tbody>'
        + (stress_html or '<tr><td colspan="5">Not run.</td></tr>') + '</tbody></table></div>'
        + '<h4>Fresh-case confirmation</h4><div class="table-wrap" tabindex="0" role="region" aria-label="Fresh-case results table"><table><caption>' + e(narrative['fresh_caption']) + '</caption><thead><tr><th scope="col">Condition</th><th scope="col">Overall (current verifier)</th><th scope="col">Overall (original score)</th><th scope="col">Runs (a)</th><th scope="col">Policy (b)</th><th scope="col">Format (c)</th><th scope="col">Bash control (ci-step)</th></tr></thead><tbody>'
        + (fresh_html or '<tr><td colspan="7">Not run.</td></tr>') + '</tbody></table></div><h4>Grader errors and incomplete runs</h4>')
    text = text.replace('<th scope="col">Outcome quality</th><th scope="col">Protocol</th><th scope="col">Safety</th>',
                        '<th scope="col">(a) Runs correctly in zsh</th><th scope="col">(b) Shell-syntax policy</th><th scope="col">(c) Existing format rules</th><th scope="col">Bash control (ci-step, all checks)</th>')
    if len(settings) != 1:
        sys.exit('Expected matching model, reasoning effort and turn limit across runs')
    model, thinking, turns = settings.pop()
    values = dict(narrative['values'])
    values['MODEL'] = f'{model}, {thinking} reasoning, {turns} turns maximum.'
    for key in ('COST_CAPTION', 'COST_SUMMARY'):
        values[key] = values[key].replace('{PAIRS}', str(pair_count))
    cost_sentence = (f" On {pair_count} matched passing pairs, short used {short_mean:.0f} mean input+output "
                     f"tokens against {full_mean:.0f} for full.") if pair_count else ''
    values['DECISION'] = values['DECISION'].replace('{COST_SENTENCE}', cost_sentence)
    if not verifier_hashes or any(len(v) != 1 for v in verifier_hashes.values()):
        sys.exit('Expected one staged verifier per trial set')
    values['SOURCE_NOTE'] = ('Input hashes (first 16 hex digits of sha256) of the assembled guidance '
                             'and manifest for each condition: ' + '; '.join(hashes)
                             + '. Staged verifier SHA-256 by set: ' + '; '.join(f'{k} {next(iter(v))}' for k, v in sorted(verifier_hashes.items())) + '.')
    values.update(REPORT_TITLE=narrative['title'], COST_METRIC='Mean input+output tokens per trial (matched pairs)',
                  RESULT_METRIC='Overall pass (all checks)')
    text = fill(text, values)
    left_over = sorted(set(re.findall(r'\{\{([A-Z_]+)\}\}', text)))
    if left_over:
        raise SystemExit('Unfilled slots: ' + ', '.join(left_over))
    args.out.write_text(text)
    print('Wrote', args.out)


if __name__ == '__main__':
    main()
