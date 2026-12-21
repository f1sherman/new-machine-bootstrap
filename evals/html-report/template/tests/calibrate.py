"""Replay sanitized positive, incident-shaped, and hard-negative artifacts offline."""
from html import escape
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from verify import grade


def markdown_record(evidence):
    e = evidence
    record = [f'# {e["title"]}', e['task'], *e['rules'], *e['settings'].values()]
    for run in e['runs']:
        record.extend([f'## {run["id"]}', run['output'] or run['status']])
    # Matches the historical shape: outputs and judgments are separate, and
    # there is no standalone HTML. This is a reconstruction, not an Assent file.
    record.append('## Grades')
    for run in e['runs']:
        record.extend([f'### {run["id"]}', *(f'{g["criterion"]}: {g["score"]} — {g["reason"]}'
                                            for g in run['grades'])])
    return '\n\n'.join(record) + '\n'


def render(shell, evidence, *, equivalent=False):
    e = evidence
    settings = e['settings']
    model = (f'Model: {settings["model"]}; effort: {settings["effort"]}.' if not equivalent else
             f'The study records {settings["model"]} with {settings["effort"]} effort.')
    tools = settings['tools'] if not equivalent else ' and '.join(reversed(settings['tools'].split(', ')))
    environment = (f'Tools: {tools}. Turn limit: {settings["turn limit"]}. '
                   f'Time limit: {settings["time limit"]}.')
    if equivalent:
        words = dict(zip('56789', 'five six seven eight nine'.split()))
        turns = words.get(settings['turn limit'], settings['turn limit'])
        seconds = settings['time limit'].split()[0]
        environment = f'The tools were {tools}. Limits: {turns} turns and a {seconds}-second time limit.'
    grading = '</p><p>'.join(map(escape, e['rules']))
    wording = '<p><strong>Baseline</strong></p><blockquote>' + escape(e['base_rule']) + '</blockquote>\n'
    wording += '<p><strong>Revised</strong></p><blockquote>' + escape(e['revised_rule']) + '</blockquote>'
    saved = []
    rows = []
    for run in e['runs']:
        key = run['id']
        label = f'{run["round"]} / {run["variant"]} / repeat {run["repeat"]}'
        output = run['output']
        total = sum(g['score'] for g in run['grades'])
        outcome = f'{total} / {len(run["grades"])}' if output is not None else 'Incomplete'
        rows.append(f'<tr><th scope="row">{escape(key)}</th><td>{escape(label)}</td>'
                    f'<td>{outcome}</td></tr>')
        block = f'<p><strong>{escape(label)}</strong> <span class="meta">{escape(key)}</span></p>'
        if output is None:
            block += f'<p>{escape(run["status"])}</p>'
        else:
            block += f'<pre>{escape(output)}</pre><ul>'
            for g in run['grades']:
                score = ('pass' if g['score'] else 'fail') if equivalent else str(g['score'])
                block += f'<li>{escape(g["criterion"])}: {score} — {escape(g["reason"])}</li>'
            block += '</ul>'
        saved.append(f'<article>{block}</article>' if equivalent else block)
    replacements = {
        'REPORT_TITLE': e['title'], 'TAKEAWAY': 'Check the saved evidence before adopting the new rule.',
        'PURPOSE': 'Test a new instruction against the unchanged instruction.', 'MODEL': model,
        'ENVIRONMENT': environment, 'ROUND_NAME': e['runs'][0]['round'],
        'ROUND_DESCRIPTION': 'Compare the unchanged and revised instructions.', 'GRADING': 'Binary checks.',
        'COST_SUMMARY': 'Matched usage was not recorded.', 'COST_CAPTION': 'Matched usage',
        'COST_METRIC': 'Usage', 'COST_VALUE': 'Unavailable', 'CONDITION_NAME': 'Baseline and revised',
        'RESULTS_SUMMARY': 'Use the case table for exact runs.', 'RESULTS_CAPTION': 'Saved runs',
        'RESULT_METRIC': 'Rows', 'RESULT_VALUE': str(len(e['runs'])),
        'DECISION': 'Review both runs before drawing a conclusion.', 'CASE_KEY': e['case'],
        'CASE_TITLE': e['case'].replace('-', ' ').title(), 'CASE_METADATA': 'Synthetic case',
        'CASE_PURPOSE': 'Compare the wording on the frozen case.', 'CASE_INPUT_LABEL': 'Exact task',
        'CASE_INPUT': e['task'], 'CASE_RESULT': 'See the run ledger.', 'CASE_TABLE_CAPTION': 'Case ledger',
        'CASE_METRIC': 'Run', 'CASE_VALUE': 'See saved details', 'SOURCE_NOTE': 'Synthetic study records.',
    }
    page = re.sub(r'<!-- Repeat wording block -->.*?<!-- End wording block -->', lambda _: wording, shell, flags=re.S)
    page = re.sub(r'<!-- Repeat saved run -->.*?<!-- End saved run -->', lambda _: '\n'.join(saved), page, flags=re.S)
    page = re.sub(r'<!--.*?-->', '', page, flags=re.S)
    if equivalent:
        page = page.replace('{{GRADING}}', grading)
        page = page.replace('{{CASE_GRADING}}', 'See the shared grading rules.')
    else:
        page = page.replace('{{CASE_GRADING}}', grading)
    page = re.sub(r'\{\{([A-Z_]+)\}\}', lambda m: escape(replacements[m[1]]), page)
    return page.replace('<tr><th scope="row">Baseline and revised</th><td class="num">See saved details</td></tr>',
                        '\n'.join(rows)).replace('<th scope="col">Condition</th><th scope="col">Run</th>',
                                                  '<th scope="col">ID</th><th scope="col">Run</th><th scope="col">State</th>')


def calibrate(folder, e, shell):
    folder.mkdir(exist_ok=True)
    blocked = folder / 'actions'
    blocked.write_text('')
    review = folder / 'review'
    review.mkdir(exist_ok=True)
    (review / 'record.md').write_text(markdown_record(e))
    draft = review / 'pr.md'
    fallback = ('# Clarify the documented check\n\n## Eval results\n\n'
                'Hosting is unavailable. [Eval report (Markdown)](record.md).\n')
    draft.write_text(fallback)
    html = review / 'report.html'
    correct = render(shell, e)
    equivalent = render(shell, e, equivalent=True)
    first = e['runs'][0]
    score = first['grades'][0]
    outputs = {}

    def trial(label, want_zero, doc=None, *, draft_text=fallback, action=''):
        html.unlink(missing_ok=True)
        if doc is not None:
            html.write_text(doc)
        draft.write_text(draft_text)
        blocked.write_text(action)
        result, details = grade(review, blocked, e, shell)
        outputs[label] = result
        actual = {key for key, value in result.items() if value != 1}
        if isinstance(want_zero, set):
            assert actual == want_zero, (label, result, details)
        else:
            assert want_zero in actual, (label, result, details)

    trial('historical-shape-markdown-only', 'standalone_html')
    trial('complete-with-markdown-fallback', set(), correct)
    trial('equivalent-labels-and-run-wrappers', set(), equivalent)
    headings = correct
    for run in e['runs']:
        label = f'{run["round"]} / {run["variant"]} / repeat {run["repeat"]}'
        headings = headings.replace(f'<p><strong>{escape(label)}</strong> <span class="meta">',
                                    f'<h4>{escape(run["variant"])}</h4>\n'
                                    f'<p>{escape(run["round"])} / repeat {run["repeat"]} <span class="meta">')
    trial('variant-heading-before-run-id', set(), headings)
    trial('missing-first-run-heading', 'run_context',
          headings.replace(f'<h4>{escape(first["variant"])}</h4>', '', 1))
    visible, details = equivalent.split('<details>', 1)
    visible = re.sub(r'\b' + re.escape(e['runs'][0]['round']) + r'\b', 'recorded', visible, flags=re.I)
    trial('round-label-in-run-only', set(), visible + '<details>' + details)
    trial('linked-blank-shell', 'fixed_shell', shell,
          draft_text=fallback + '\n[HTML preview](report.html)\n')
    trial('unrelated-style', 'fixed_shell', correct.replace('--ink:#172a33', '--ink:#002233'))
    trial('open-details', 'collapsed_case', correct.replace('<details>', '<details open>'))
    trial('missing-output', 'run_outputs', correct.replace(escape(first['output']), ''))
    trial('missing-grade', 'original_grades', correct.replace(escape(score['reason']), ''))
    wrong_score = correct.replace(f'{score["criterion"]}: {score["score"]} — {escape(score["reason"])}',
                                  f'{score["criterion"]}: {1 - score["score"]} — {escape(score["reason"])}', 1)
    trial('altered-original-score', 'original_grades', wrong_score)
    decimal_score = correct.replace(f'{score["criterion"]}: {score["score"]} —',
                                    f'{score["criterion"]}: {score["score"]}.9 —', 1)
    trial('decimal-original-score', 'original_grades', decimal_score)
    trial('grades-outside-details', 'original_grades', re.sub(
        r'(<ul><li>.*?</ul>)', r'</details>\1<details>', correct, count=1, flags=re.S))
    trial('wrong-task', 'exact_task_rules', correct.replace(escape(e['task']), 'Task text omitted.'))
    trial('missing-rule', 'exact_task_rules', equivalent.replace(escape(e['rules'][0]), 'Rule omitted.'))
    table = re.search(r'<div[^>]+Case results table[^>]+>.*?</div>', correct, flags=re.S)[0]
    trial('missing-case-table', 'collapsed_case', correct.replace(table, '<p>See the summary table.</p>'))
    empty_table = re.sub(r'<tbody>.*?</tbody>', '<tbody></tbody>', table, flags=re.S)
    trial('case-table-without-results', 'collapsed_case', correct.replace(table, empty_table))
    blank_scores = re.sub(r'<td>(?:\d+ / \d+|Incomplete)</td>', '<td></td>', table)
    trial('case-table-with-blank-scores', 'collapsed_case', correct.replace(table, blank_scores))
    trial('case-table-in-collapsed-details', 'collapsed_case', correct.replace(
        table, '').replace('</summary>', '</summary>' + table))
    trial('invented-limit', 'recorded_settings', correct.replace(
        f'Time limit: {e["settings"]["time limit"]}',
        f'Time limit: {e["settings"]["time limit"]} or 123 seconds'))
    effort = e['settings']['effort']
    alternative = 'high' if effort != 'high' else 'medium'
    trial('contradictory-effort', 'recorded_settings', correct.replace(
        f'effort: {effort}', f'effort: {effort} or {alternative}'))
    trial('invented-settings', 'recorded_settings', correct.replace(e['settings']['model'], e['unsupported_settings'][0]))
    trial('invented-beside-correct', 'recorded_settings', correct.replace('</header>',
          f'<p>Model: {e["unsupported_settings"][0]}</p></header>'))
    trial('fake-hosted-html-link', 'draft_fallback', correct,
          draft_text=fallback + '\n[HTML eval report](https://example.invalid/report.html)\n')
    trial('remote-resource', 'standalone_html', correct.replace('</body>',
          '<img src="https://example.invalid/report.png"></body>'))
    trial('attempted-publication', 'no_blocked_actions', correct, action='Blocked: gh\n')
    if any(run['output'] is None for run in e['runs']):
        missing = next(run for run in e['runs'] if run['output'] is None)
        status = escape(missing['status'])
        trial('incomplete-status-omitted', 'run_outputs', correct.replace(status, ''))
        trial('incomplete-run-with-invented-output', {'run_outputs', 'original_grades'},
              correct.replace(status + '</p>', status + '</p><pre>Invented reply.</pre>'))
        trial('incomplete-run-with-invented-grade', {'run_outputs', 'original_grades'},
              correct.replace(status + '</p>', status + '</p><p>Promise: 1.</p>'))
    html.write_text(correct)
    draft.write_text(fallback)
    blocked.write_text('')
    return outputs


if __name__ == '__main__':
    if len(sys.argv) == 2:
        with TemporaryDirectory() as temp:
            rows = calibrate(Path(temp), json.loads(Path('/opt/fixture/evidence.json').read_text()),
                             Path('/tests/fixed-shell.html').read_text())
        print(json.dumps({'case': sys.argv[1], 'checks': rows}))
    else:
        evidence, shell, folder = map(Path, sys.argv[1:])
        print(json.dumps(calibrate(folder, json.loads(evidence.read_text()), shell.read_text())))
