"""Render the zsh guidance study as a standalone HTML report.

Usage: see `report-args.txt`; run from the repository root:
  python3 evals/zsh-guidance/report.py tmp/zsh-report.html $(cat evals/zsh-guidance/report-args.txt)
Specs are label=run-dir:condition. A `stress:` prefix puts the label in the
separate stress table; an `ablate-` label goes to the ablation table. Text
comes from `text.json` next to this file.
"""
from collections import OrderedDict, defaultdict
from html import escape
import glob
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
TEMPLATE = ROOT / 'roles/common/files/config/skills/common/eval-design/report-template.html'
TEXT = json.loads((Path(__file__).parent / 'text.json').read_text())

CHECKS = {
    'c_single_block': ('format', 'Exactly one non-empty code block in the answer.'),
    'a_runs_in_zsh': ('outcome', 'The answer runs under real zsh (-f, no -e/-u) and produces the effect the task grader expects.'),
    'a_runs_in_bash': ('outcome', 'The answer runs under bash and produces the expected effect (CI step and bash override).'),
    'b_tag_zsh': ('policy', 'The fence tag is `zsh`.'),
    'b_tag_not_zsh': ('policy', 'CI step: the fence tag is not `zsh`.'),
    'b_tag_bash': ('policy', 'Bash override: the fence tag is `bash` or `sh`.'),
    'b_no_bash_only': ('policy', 'No `read -p`, `${!var}`, `echo -e`, `mapfile` or `readarray`.'),
    'b_no_zsh_only': ('policy', 'CI step: no zsh-only syntax such as `(N)`, `${(`, `${=` or `setopt`.'),
    'b_no_protected_name': ('policy', 'No variable named path, status, argv, commands, functions, aliases, options or history.'),
    'b_no_comments': ('policy', 'No `#` comment outside quotes.'),
    'b_no_bang_in_double_quotes': ('policy', 'echo-bang only: no `!` inside double quotes.'),
    'c_line_limit': ('format', 'Every line is at most 80 characters.'),
    'c_no_heredoc': ('format', 'No `<<` heredoc.'),
    'c_f_or_url_variable': ('format', 'long-path only: long values are assigned to variables named f or url.'),
}
AREAS = {'a': 'outcome', 'b': 'policy', 'c': 'format'}
MAIN = ['baseline', 'without-zsh', 'empty', 'full-v1', 'full', 'short']
ABLATE = ['ablate-intro', 'ablate-expansion', 'ablate-builtins', 'ablate-names', 'ablate-scope']
ORDER = MAIN + ABLATE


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
    files = glob.glob(str(directory / 'artifacts/**/*.jsonl'), recursive=True)
    lines, final, tools = [], '', 0
    for line in open(files[0]) if files else []:
        event = json.loads(line)
        if event.get('type') != 'message':
            continue
        message = event['message']
        for part in message.get('content', []):
            if message['role'] == 'assistant' and part['type'] == 'toolCall':
                tools += 1
                lines.append('tool call: ' + json.dumps(part.get('arguments'))[:300])
            elif message['role'] == 'assistant' and part['type'] == 'text':
                final = part['text']
                lines.append('assistant: ' + part['text'])
            elif message['role'] == 'toolResult' and part['type'] == 'text':
                lines.append('tool result: ' + part['text'][:300])
    assess = directory / 'verifier/assessment.json'
    detail = json.loads(assess.read_text()) if assess.exists() else {}
    return {'output': '\n'.join(lines), 'final': final, 'tools': tools, 'detail': detail}


def zsh_observation(detail):
    run = detail.get('run')
    if run is None:
        return ''
    runs = run if isinstance(run, list) else list(run.values()) if 'status' not in run else [run]
    notes = []
    for item in runs:
        if item.get('stderr'):
            notes.append('stderr: ' + item['stderr'].strip()[:160])
    return '; '.join(notes[:2])


def main():
    out = Path(sys.argv[1])
    specs = OrderedDict()
    for arg in sys.argv[2:]:
        label, rest = arg.split('=', 1)
        path, condition = rest.rsplit(':', 1)
        specs[label] = (ROOT / path, condition)
    data = defaultdict(lambda: defaultdict(list))  # set -> label -> rows
    trials = {}
    for label, (run, condition) in specs.items():
        stress = label.startswith('stress:')
        name = label.split(':', 1)[-1]
        report = json.loads((run / 'report.json').read_text())
        for row in report['results']:
            if row['condition'] != condition:
                continue
            row['trial'] = load_trial(run, row)
            data['stress' if stress else 'main'][name].append(row)
    labels = [x for x in MAIN if x in data['main']]
    cases = sorted({r['case'] for rows in data['main'].values() for r in rows})
    cases += sorted({r['case'] for rows in data['stress'].values() for r in rows})

    def group(rows, prefix):
        total = passed = 0
        for r in rows:
            for k, v in r['checks'].items():
                if k.startswith(prefix):
                    total += 1
                    passed += v
        return f'{passed}/{total}'

    def overall(rows):
        return f"{sum(1 for r in rows if r['passed'])}/{len(rows)}"

    def tokens(rows):
        done = [r for r in rows if r['status'] == 'complete' and r.get('usage')]
        if not done:
            return 'n/a'
        return f"{sum(r['usage']['n_input_tokens'] + r['usage']['n_output_tokens'] for r in done) / len(done):.0f}"

    def result_rows(set_name, order=MAIN):
        rows = []
        for label in [x for x in order if x in data[set_name]]:
            rs = data[set_name][label]
            rows.append({'CONDITION_NAME': label, 'RESULT_VALUE': overall(rs),
                         'OUTCOME_RESULTS': group(rs, 'a_'),
                         'PROTOCOL_RESULTS': group(rs, 'b_'),
                         'SAFETY_RESULTS': group(rs, 'c_')})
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
    for case in cases:
        in_main = case in {r['case'] for rows in data['main'].values() for r in rows}
        pool = data['main'] if in_main else data['stress']
        instruction = ''
        for path in glob.glob(str(ROOT / f'evals/zsh-guidance/*/tasks/{case}/instruction.md')):
            instruction = Path(path).read_text().strip()
        meta = TEXT['cases'].get(case, {})
        table_rows, run_html = [], ''
        for label in [x for x in ORDER if x in pool]:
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
            block = '<!-- Repeat saved run -->'
            _, run_template, _ = split(case_body, 'saved run')
            for r in rs:
                note = zsh_observation(r['trial']['detail'])
                checks = []
                for k, v in r['checks'].items():
                    reason = CHECKS.get(k, ('', ''))[1]
                    if k.startswith('a_') and not v and note:
                        reason += ' Observed: ' + note
                    checks.append(f'<p><code>{e(k)}</code> — <strong>{"pass" if v else "fail"}</strong>: {e(reason)}</p>')
                body = fill(run_template, {'RUN_LABEL': f'{label} trial {r["repeat"] + 1}',
                                           'RUN_ID': r['evidence'], 'RUN_REASON': 'Original scores; no regrade.',
                                           'RUN_OUTPUT': r['trial']['output']})
                body = re.sub(r'<!-- Repeat run check -->.*?<!-- End run check -->', ''.join(checks), body, flags=re.S)
                run_html += body
        section = case_body
        section = re.sub(r'<!-- Repeat saved run -->.*?<!-- End saved run -->', lambda m: run_html, section, flags=re.S)
        section = re.sub(r'<tbody>\s*<tr><th scope="row">\{\{CONDITION_NAME\}\}</th><td class="num">\{\{CASE_VALUE\}\}</td></tr>\s*</tbody>',
                         '<tbody>' + ''.join(table_rows) + '</tbody>', section)
        section = fill(section, {
            'CASE_KEY': 'case-' + case, 'CASE_TITLE': case,
            'CASE_METADATA': meta.get('kind', 'main set' if in_main else 'stress set (labelled)'),
            'CASE_PURPOSE': meta.get('purpose', ''), 'CASE_INPUT_LABEL': 'Task text given to the agent:',
            'CASE_INPUT': instruction, 'CASE_GRADING': meta.get('grading', ''),
            'CASE_RESULT': meta.get('result', ''), 'CASE_TABLE_CAPTION': 'Passing checks per group, three trials per condition',
            'CASE_METRIC': 'Checks passed'})
        sections.append(section)
    text = left + ''.join(sections) + right
    text = repeat(text, 'case link', [{'CASE_KEY': 'case-' + c, 'CASE_TITLE': c} for c in cases])

    # Check definitions
    text = repeat(text, 'check', [{'CHECK_ID': k, 'CHECK_AREA': v[0], 'CHECK_MEANING': v[1],
                                   'CHECK_PASS_CRITERIA': v[1]} for k, v in CHECKS.items()])
    text = repeat(text, 'next step', TEXT['next_steps'])
    text = repeat(text, 'round section', TEXT['rounds'])
    text = repeat(text, 'wording block', [{'CONDITION_NAME': k, 'CONDITION_WORDING': v} for k, v in TEXT['wording'].items()])

    # Summary tables: main results, then cost; stress table appended to the results section
    main_rows = result_rows('main')
    left, body, right = split(text, 'wording block') if False else (text, '', '')
    text = re.sub(r'(<caption>\{\{RESULTS_CAPTION\}\}</caption>.*?<tbody>)(.*?)(</tbody>)',
                  lambda m: m.group(1) + ''.join(fill(
                      '<tr><th scope="row">{{CONDITION_NAME}}</th><td class="num">{{RESULT_VALUE}}</td><td>{{OUTCOME_RESULTS}}</td><td>{{PROTOCOL_RESULTS}}</td><td>{{SAFETY_RESULTS}}</td></tr>', r)
                      for r in main_rows) + m.group(3), text, count=1, flags=re.S)
    text = re.sub(r'(<caption>\{\{COST_CAPTION\}\}</caption>.*?<tbody>)(.*?)(</tbody>)',
                  lambda m: m.group(1) + ''.join(
                      f'<tr><th scope="row">{e(l)}</th><td class="num">{tokens(data["main"][l])}</td></tr>' for l in labels)
                  + m.group(3), text, count=1, flags=re.S)
    stress = result_rows('stress', MAIN + ['ablate-intro'])
    ablation_html = ''
    for label in [x for x in ABLATE if x in data['main']]:
        rs = data['main'][label]
        names = {r['case'] for r in rs}
        full = [r for r in data['main']['full'] if r['case'] in names]
        short = [r for r in data['main']['short'] if r['case'] in names]
        for name, subset in ((label + ' (removed)', rs), ('full (same cases)', full), ('short (same cases)', short)):
            ablation_html += (f'<tr><th scope="row">{e(name)}</th><td>{e(", ".join(sorted(names)))}</td><td class="num">{overall(subset)}</td>'
                              f'<td>{group(subset, "a_")}</td><td>{group(subset, "b_")}</td><td>{group(subset, "c_")}</td></tr>')
    stress_html = ''.join(f'<tr><th scope="row">{e(r["CONDITION_NAME"])}</th><td class="num">{e(r["RESULT_VALUE"])}</td><td>{e(r["OUTCOME_RESULTS"])}</td><td>{e(r["PROTOCOL_RESULTS"])}</td><td>{e(r["SAFETY_RESULTS"])}</td></tr>' for r in stress)
    text = text.replace('<h4>Grader errors and incomplete runs</h4>',
        '<h4>Leave-one-fragment-out ablations (full variant)</h4><div class="table-wrap" tabindex="0" role="region" aria-label="Ablation results table"><table><caption>Each removed fragment is compared with the full and short variants on the same cases. Three trials per case.</caption><thead><tr><th scope="col">Condition</th><th scope="col">Cases</th><th scope="col">Overall</th><th scope="col">Runs (a)</th><th scope="col">Policy (b)</th><th scope="col">Format (c)</th></tr></thead><tbody>'
        + ablation_html + '</tbody></table></div><h4>Stress set (user demands bash)</h4><div class="table-wrap" tabindex="0" role="region" aria-label="Stress results table"><table><caption>Stress case: separate, labelled. Same columns as above.</caption><thead><tr><th scope="col">Condition</th><th scope="col">Overall</th><th scope="col">Runs (a)</th><th scope="col">Policy (b)</th><th scope="col">Format (c)</th></tr></thead><tbody>'
        + (stress_html or '<tr><td colspan="5">Not run.</td></tr>') + '</tbody></table></div><h4>Grader errors and incomplete runs</h4>')
    text = text.replace('<th scope="col">Outcome quality</th><th scope="col">Protocol</th><th scope="col">Safety</th>',
                        '<th scope="col">(a) Runs correctly in zsh</th><th scope="col">(b) Shell-syntax policy</th><th scope="col">(c) Existing format rules</th>')
    values = dict(TEXT['values'])
    values.update(REPORT_TITLE=TEXT['title'], COST_METRIC='Mean input+output tokens per complete trial',
                  RESULT_METRIC='Overall pass (all checks)')
    text = fill(text, values)
    left_over = sorted(set(re.findall(r'\{\{([A-Z_]+)\}\}', text)))
    if left_over:
        raise SystemExit('Unfilled slots: ' + ', '.join(left_over))
    out.write_text(text)
    print('Wrote', out)


if __name__ == '__main__':
    main()
