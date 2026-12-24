"""Render a private standalone HTML preview; never publish or change scores."""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from html import escape
import io
import json
from pathlib import Path
import re
import tomllib

from evals.runner.run import ROOT, audit, digest, save, summarize

TEMPLATE = 'roles/common/files/config/skills/common/eval-design/report-template.html'


def fill(text, values):
    return re.sub(r'\{\{([A-Z_]+)\}\}',
        lambda match: (escape(str(values[match[1]]), quote=True)
            .replace('{', '&#123;').replace('}', '&#125;')) if match[1] in values else match[0], text)


def block(text, name):
    start, end = '<!-- Repeat ' + name + ' -->', '<!-- End ' + name + ' -->'
    left, middle = text.split(start, 1)
    body, right = middle.split(end, 1)
    return left, body, right


def repeat(text, name, values):
    left, body, right = block(text, name)
    return left + ''.join(fill(body, value) for value in values) + right


def key(row):
    return tuple(row.get(name) for name in ('block', 'case', 'repeat', 'condition'))


def observations(manifest, report):
    saved = {}
    for row in report['results'] + report['errors']:
        if row.get('phase') == 'image-prebuild':
            continue
        if key(row) in saved:
            raise ValueError('Duplicate recorded trial; preserve and review the original evidence')
        saved[key(row)] = row
    planned = {key(row) for row in manifest['matrix']}
    if saved.keys() - planned:
        raise ValueError('Recorded rows are outside the frozen matrix')
    return [{**saved.get(key(row), {'status': 'unstarted'}), **row,
             'case_id': row.get('case_id', row['case']), '_index': index}
            for index, row in enumerate(manifest['matrix'])]


def task_limits(run, manifest):
    limits = {}
    for row in manifest['matrix']:
        identity = f"{row['condition']}/{row['case']}"
        if identity in limits:
            continue
        file = run / 'tasks' / row['condition'] / row['case'] / 'task.toml'
        config = tomllib.loads(file.read_text()) if file.is_file() else {}
        limits[identity] = {role: config.get(role, {}).get('timeout_sec')
                            for role in ('agent', 'verifier')}
    return limits


def binary(score):
    return type(score) in (int, float) and score in (0, 1)


def trial_output(run, row, manifest, receipts, report_sealed):
    # Saved evidence paths are relocation hints, not trial identities.
    expected = f"run-{row['_index']}-{manifest['owner'][:8]}"
    name = row.get('job_name', expected)
    job = run / 'jobs' / name
    if name not in (expected, expected + '-setup-recovery') or job.resolve() != job:
        raise ValueError('Invalid retained job path')
    recovery = run / 'jobs' / (expected + '-setup-recovery')
    if not report_sealed and (name != expected or recovery.exists()):
        return 'Recovery selection could not be verified. Observations withheld.'
    trials = set()
    original = None
    files = set(job.glob('*/result.json'))
    files.update(run / key for key in receipts if key.startswith(f'jobs/{name}/')
                 and key.count('/') == 3 and key.endswith('/result.json'))
    issue = None
    for file in files:
        if file.resolve() != file or not file.is_relative_to(job):
            raise ValueError('Invalid retained result path')
        if not file.is_file() or receipts.get(str(file.relative_to(run))) != digest(file):
            issue = 'Trial result missing from receipts or changed after sealing. Observations withheld.'
            break
        try:
            value = json.loads(file.read_text())
        except (ValueError, OSError):
            continue
        if isinstance(value, dict) and 'task_name' in value:
            if value['task_name'] != row['case']:
                return 'Trial task does not match the planned case. Observations withheld.'
            trials.add(file.parent)
            if isinstance(value.get('verifier_result'), dict):
                original = value['verifier_result'].get('rewards')
    if issue:
        trials.clear()
        original = None
    identified = len(trials) == 1
    if not trials:
        trials = {file.parent.parent for file in job.glob('*/agent/pi.txt')}
    if len(trials) != 1:
        return issue or 'No unique native trial recorded for this row.'
    checks = row.get('checks')
    matching = (isinstance(checks, dict) and bool(checks) and checks == original
                and all(binary(score) for score in checks.values())
                and all(binary(score) for score in original.values()))
    if isinstance(original, dict) and (not matching or row['status'] != 'complete'):
        row['original'] = original
        if 'checks' not in row:
            row['display_checks'] = {'unvalidated_original_checks': original}
        else:
            row['display_checks'] = {'unvalidated_original_checks': original, 'reported_checks': row['checks']}
    trial = trials.pop()
    if trial.resolve() != trial or not trial.is_relative_to(job):
        raise ValueError('Invalid retained trial path')
    file = trial / 'agent/pi.txt'
    assessment = trial / 'verifier/assessment.json'
    if any(not path.resolve().is_relative_to(trial.resolve()) for path in (file, assessment)):
        raise ValueError('Native output or assessment escapes the retained trial')
    def sealed(path):
        return path.is_file() and receipts.get(str(path.relative_to(run))) == digest(path)

    native_ok = sealed(file)
    assessment_ok = identified and sealed(assessment)
    row['trial_verified'] = native_ok and matching and (assessment_ok or not assessment.exists())
    events = file.read_text().splitlines() if native_ok else []
    lines = [] if events else ['Native output is unavailable.']
    turn_starts, settlement = 0, None
    for line in events:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get('type') == 'turn_start':
            turn_starts += 1
        elif event.get('type') == 'agent_settled':
            settlement = event.get('aborted')
        if event.get('type') != 'message_end':
            continue
        message = event.get('message', {})
        if message.get('role') not in ('assistant', 'toolResult'):
            continue
        for part in message.get('content', []):
            if part.get('type') == 'text':
                lines.append(message['role'] + ': ' + part['text'])
            elif part.get('type') == 'toolCall':
                lines.append('tool ' + part.get('name', '') + ': ' + json.dumps(part.get('arguments', {})))
    lines.append('Native settlement: ' + json.dumps({'aborted': settlement,
        'turn_start_events': turn_starts if events else None, 'model_turn_limit': manifest.get('max_turns')}))
    if issue:
        lines.append(issue)
    elif assessment.exists() and not assessment_ok:
        lines.append('Unverified assessment. Observations withheld.')
    if assessment_ok:
        raw = assessment.read_text()
        lines += ['Verifier observations:', raw]
        try:
            data = json.loads(raw)
        except ValueError:
            data = None
        if isinstance(data, dict) and isinstance(data.get('observations'), dict):
            row['observed_items'] = data['observations']
    return '\n'.join(lines) or 'No readable text or tool evidence is available.'


def relative_change(before, after):
    if not before:
        return 'Undefined because the baseline is zero'
    return f'{(after - before) / before:+.2%}'


def repeat_row(text, slot, records):
    start = text.rindex('<tr>', 0, text.index('{{' + slot + '}}'))
    end = text.index('</tr>', start) + len('</tr>')
    return text[:start] + ''.join(fill(text[start:end], item) for item in records) + text[end:]


def trial_ids(group):
    return {(row.get('block'), row['case'], row['repeat']) for row in group}


def verdict(row, verified):
    if row['status'] != 'complete':
        return row['status'].capitalize()
    if not verified:
        return 'Complete (unverified)'
    return 'Pass' if row['passed'] else 'Fail'


def comparison_rows(rows, complete):
    descriptions = {'current': 'Baseline instructions', 'without': 'Selected instruction removed',
                    'empty': 'No instructions in the tested component'}
    groups = {}
    for row in rows:
        groups.setdefault((row.get('block'), row['condition']), []).append(row)
    for (block_id, name), group in groups.items():
        baseline = groups.get((block_id, 'current'), [])
        passed = sum(bool(row.get('passed')) for row in group)
        rate = passed / len(group)
        points = relative = 'No matched baseline'
        if name == 'current':
            points = relative = 'Baseline'
        elif not complete:
            points = relative = 'Comparison withheld: incomplete or unverified study'
        elif trial_ids(group) == trial_ids(baseline):
            before = sum(bool(row['passed']) for row in baseline) / len(baseline)
            points = f'{100 * (rate - before):+.2f}'
            relative = relative_change(before, rate)
        label = f'{block_id} / {name}' if block_id else name
        yield {'VERSION_ROLE_AND_ID': label, 'CHANGE_AND_PURPOSE': descriptions.get(name, name),
               'ORIGINAL_COUNT': f'{passed:,} of {len(group):,}' if complete else 'Incomplete or unverified',
               'REVIEWED_COUNT': 'Not assessed', 'REVIEWED_PASS_PERCENT': f'{rate:.2%}' if complete else 'Unavailable',
               'SIGNED_POINT_DIFFERENCE': points, 'SIGNED_PERCENT_OR_EXPLANATION': relative}


def check_tables(text, manifest, rows, report, verified):
    # Frozen templates describe these loops in prose rather than naming their starts.
    for prefix, name in [('every defined check', 'check'), ('each distinct failure', 'next step'),
                         ('each check', 'run check')]:
        text = re.sub('<!-- Repeat for ' + prefix + '[^>]*-->', '<!-- Repeat ' + name + ' -->', text)
    definitions, gaps, incomplete, results = {}, [], [], []
    cases = manifest.get('inventory', {}).get('cases', {})
    names = {}
    for row in rows:
        case = row.get('case_id', row['case'])
        metadata = cases.get(case, {})
        ids = names.setdefault(case, set())
        ids.update(name for link in metadata.get('coverage', []) for name in link['checks'])
        if isinstance(metadata.get('check_definitions'), dict):
            ids.update(metadata['check_definitions'])
        if isinstance(row.get('checks'), dict):
            ids.update(row['checks'])
        ids.update(row['original'])
    for row in rows:
        case = row.get('case_id', row['case'])
        specs = cases.get(case, {}).get('check_definitions', {})
        checks = row.get('checks', {})
        original = row['original']
        row['details'] = []
        areas = {'outcome': [], 'protocol': [], 'safety': []}
        label = f"{row.get('block', 'legacy')} / {case} / r{row['repeat']} / {row['condition']}"
        problems = []
        if not isinstance(checks, dict):
            problems.append('Unverified: invalid check data')
            checks = {}
        if row['status'] != 'complete':
            incomplete.append(f"{label}: {row['status']} {row.get('error', '')}")
            problems.append(row['status'])
        missing, failed = [], []
        for name in sorted(names[case] | row['observed_items'].keys()):
            spec = specs.get(name, {}) if isinstance(specs, dict) else None
            if not isinstance(spec, dict) or not all(isinstance(value, str) for value in spec.values()):
                problems.append('Invalid definition: ' + name)
                spec = {}
            if 'area' in spec and spec['area'] not in areas:
                problems.append('Invalid area for ' + name + ': ' + spec['area'])
            area = spec.get('area') if spec.get('area') in areas else 'Unclassified'
            definitions[case, name] = {'CHECK_ID': name, 'CHECK_AREA': area,
                'CHECK_MEANING': case + ': ' + spec.get('meaning', 'No definition supplied.'),
                'CHECK_PASS_CRITERIA': spec.get('criteria', 'Consult the frozen verifier; no criteria supplied.')}
            score = checks.get(name) if row['status'] == 'complete' else None
            observed = row.get('observed_items', {}).get(name)
            score_label = score
            if score is not None and not binary(score):
                score_label = 'Invalid score: ' + str(score)
                problems.append('Invalid score: ' + name)
                score = None
            elif score is not None and not verified:
                score_label = 'Unvalidated report: ' + str(score)
                problems.append('Unverified grade: ' + name)
                score = None
            elif score is None:
                score_label = 'Unvalidated original: ' + str(original[name]) if name in original else 'Not graded'
                if row['status'] == 'complete':
                    problems.append('Not graded: ' + name)
            if name in original and name in checks and row['status'] == 'complete':
                score_label = f"{score_label}; sealed original: {original[name]}"
            reason = observed
            if not isinstance(observed, str) or not observed.strip():
                reason = 'No item observation supplied. Inspect the saved evidence before drawing a conclusion.'
                if score is not None:
                    missing.append(name)
            if score == 0:
                failed.append(name)
            row['details'].append({'CHECK_ID': name, 'CHECK_SCORE': score_label,
                                   'CHECK_REASON': reason})
            if area in areas and score is not None:
                areas[area].append(score)
        status = ('Regraded ' if 'prior_attempt' in row else '') + row['status']
        if not verified:
            status += ' (unverified)'
        summary = '; '.join(f"{item['CHECK_ID']}: {item['CHECK_SCORE']}" for item in row['details'])
        result = {'CONDITION_NAME': label, 'RESULT_VALUE': status + ' ' + summary}
        for area, scores in areas.items():
            result[area.upper() + '_RESULTS'] = f'{sum(scores)}/{len(scores)}' if scores else 'No classified grades'
        results.append(result)
        if failed:
            problems.append('Zero scores: ' + ', '.join(failed))
        row['evidence_limit'] = 'Unknown beyond the listed observations. A reply alone does not verify an action.'
        if missing:
            row['evidence_limit'] = f"Unknown for {', '.join(missing)}. A score alone does not show what happened."
            problems.append('Missing observations: ' + ', '.join(missing))
        if problems:
            gaps.append({'AFFECTED_CHECKS_AND_RUNS': label, 'OBSERVED_PROBLEM': '; '.join(problems),
                'RECOMMENDED_ACTION': 'Review the original evidence. Regrade affected saved outputs across conditions if the verifier was wrong.',
                'SUCCESS_EVIDENCE': 'Each check has a supported grade and an observed result, or an explicit evidence gap.'})
    if not gaps:
        gaps.append({'AFFECTED_CHECKS_AND_RUNS': 'All runs', 'OBSERVED_PROBLEM': 'Review required.',
                     'RECOMMENDED_ACTION': 'Compare each observation with the saved evidence.',
                     'SUCCESS_EVIDENCE': 'The evidence supports each grade.'})
    text = repeat_row(text, 'RESULT_VALUE', results)
    text = repeat(text, 'check', definitions.values())
    if '{{VERSION_ROLE_AND_ID}}' in text:
        start = text.index('<section id="checks"')
        end = text.index('</section>', start) + len('</section>')
        checks = text[start:end].replace('<h2>All checks</h2>', '<h4>All checks</h4>')
        text = text[:start] + text[end:]
        text = text.replace('<h3>Instructions compared and results</h3>',
                            checks + '<h3>Instructions compared and results</h3>', 1)
    text = repeat(text, 'next step', gaps)
    errors = [str(item.get('error')) for item in report['errors'] if item.get('phase') == 'image-prebuild']
    return fill(text, {'OVERALL_PASS_RULE': 'A completed run passes only if all returned binary checks are 1. Missing or incomplete runs are not passes. Area counts show ones / graded checks, not overall success.',
        'GRADER_ERRORS': 'Grader defects require review. An incomplete run is not a behavioral failure.',
        'OTHER_INCOMPLETE_RUNS': f'{len(incomplete)} of {len(rows)} rows incomplete or unstarted. ' + '; '.join(errors + incomplete)})


def saved_runs(template, values):
    left, body, right = block(template, 'saved run')
    runs = []
    for value in values:
        detail = repeat(body, 'run check', value['details']) if '<!-- Repeat run check -->' in body else body
        runs.append(fill(detail, value))
    return left + ''.join(runs) + right


def render(run, output):
    run = run.resolve()
    manifest_bytes = (run / 'manifest.json').read_bytes()
    manifest = json.loads(manifest_bytes)
    manifest_hash = sha256(manifest_bytes).hexdigest()
    report = json.loads((run / 'report.json').read_text()) if (run / 'report.json').exists() else {'results': [], 'errors': []}
    replay_file = run / 'continuation.json'
    replay = json.loads(replay_file.read_text())['records'] if replay_file.exists() else []
    if replay and not report['results'] and not report['errors']:
        report['results'] = [record['regrade'] for record in replay]
    rows = observations(manifest, report)
    for row, record in zip(rows, replay):
        if 'history' in record:
            row['prior_attempt'] = {'grades': record['history'], 'regrade_trial': record['regrade_trial']}
            continue
        row['prior_attempt'] = {'original_checks': (record['original_rewards'] or {}).get('rewards'),
                                'original_error': record['original_error'], 'source': 'saved candidate, regraded',
                                'previous_status': record.get('previous_status'),
                                'previous_error': record.get('previous_error')}
    verified, audit_note = False, 'Not audited.'
    try:
        with redirect_stdout(io.StringIO()):
            audit(run)
        verified, audit_note = True, 'Read-only audit passed.'
    except (ValueError, OSError, KeyError, AttributeError) as error:
        audit_note = 'Not verified: ' + str(error)
    receipt_file = run / 'receipts.json'
    try:
        receipts = json.loads(receipt_file.read_text())
    except (ValueError, OSError):
        receipts = {}
    if not isinstance(receipts, dict):
        receipts = {}
    report_sealed = (run / 'report.json').is_file() and receipts.get('report.json') == digest(run / 'report.json')
    manifest_sealed = receipts.get('manifest.json') == manifest_hash
    for row in rows:
        row.update(display_checks=row.get('checks', 'Unavailable'), trial_verified=False,
                   observed_items={}, original={})
        row['output'] = (trial_output(run, row, manifest, receipts, report_sealed) if manifest_sealed
                         else 'Unverified manifest. Observations withheld.')
    if verified and not all(row['trial_verified'] for row in rows):
        verified, audit_note = False, 'Not verified: missing or inconsistent sealed trial evidence.'
    complete = verified and all(row.get('status') == 'complete' for row in rows)
    separate = manifest.get('result_contract') == 'task-cost-v1'
    cost_known = complete and all(row.get('cost', {}).get('status') == 'complete' for row in rows)
    template = run / 'inputs/source' / TEMPLATE
    if not template.is_file():
        template = ROOT / TEMPLATE
    text = template.read_text()
    # Remove the template's author instructions, not its visible section structure.
    text = re.sub(r'<!--.*?-->', '', text, count=1, flags=re.DOTALL)
    baseline = manifest.get('selection', {}).get('mode') == 'baseline'
    text = repeat(text, 'round section', [{'ROUND_NAME': 'Baseline only' if baseline else 'Frozen comparison',
        'ROUND_DESCRIPTION': f"{len(rows)} planned rows. {audit_note} Every original row remains visible."}])
    wording = []
    bases = set()
    for item in manifest.get('blocks', []):
        base = run / 'inputs/blocks' / item['id'] / 'current-home/.pi/agent/AGENTS.md'
        base_hash = digest(base)
        if base_hash not in bases:
            bases.add(base_hash)
            wording.append({'CONDITION_NAME': 'Shared current global guidance ' + base_hash,
                            'CONDITION_WORDING': base.read_text()})
        entry = manifest['inventory']['guidance'][item['guidance_id']]
        selected = run / 'inputs/source' / entry['source']
        purpose = run / 'inputs/source' / entry['purpose']
        wording.append({'CONDITION_NAME': item['guidance_id'] + ' purpose and coverage',
                        'CONDITION_WORDING': purpose.read_text()})
        if baseline:
            continue
        wording.append({'CONDITION_NAME': item['guidance_id'],
            'CONDITION_WORDING': 'Current source: ' + selected.read_text()
                + '\nWithout removes only this registered source unit and its compiled projections. '
                  'Empty scope: ' + item['empty_scope']})
    if not wording:
        wording = [{'CONDITION_NAME': name, 'CONDITION_WORDING': (run / f'{name}.md').read_text()}
                   for name in manifest['condition_hashes']]
    if '{{OVERALL_PASS_RULE}}' in text:
        text = check_tables(text, manifest, rows, report, verified)
    if '{{VERSION_ROLE_AND_ID}}' in text:
        if replay:
            text = text.replace('<th>Original passes / attempts</th>',
                                '<th>Latest verifier passes / attempts (includes regrades)</th>')
        text = text.replace('<th>Reviewed pass rate</th>', '<th>Verifier pass rate</th>')
        text = repeat_row(text, 'VERSION_ROLE_AND_ID', comparison_rows(rows, complete))
    text = repeat(text, 'wording block', wording)
    for row in rows:
        row['score_label'] = ('Regraded ' if 'prior_attempt' in row else '') + row['status']
    result_row = '<tr><th scope="row">{{CONDITION_NAME}}</th><td class="num">{{RESULT_VALUE}}</td></tr>'
    text = text.replace(result_row, ''.join(fill(result_row, {
        'CONDITION_NAME': f"{row.get('block', 'legacy')} / {row.get('case_id', row['case'])} / r{row['repeat']} / {row['condition']}",
        'RESULT_VALUE': row['score_label'] + ' ' + json.dumps(row['display_checks'])
            + ('; total cost: ' + row.get('cost', {}).get('status', 'unverified') if separate else '')}) for row in rows))
    cost_row = '<tr><th scope="row">{{CONDITION_NAME}}</th><td class="num">{{COST_VALUE}}</td></tr>'
    costs = []
    if complete and (not separate or cost_known):
        summary = summarize(report['results'])
        pairs = (summary['cost']['successful_matched_total_usage'] if separate
                 else summary['successful_matched_usage'])
        for pair in pairs:
            alias = manifest.get('aliases', {}).get(pair['case'])
            identity = f"{alias['block']} / {alias['case_id']}" if alias else pair['case']
            for metric, before in pair['current'].items():
                after = pair['alternative'][metric]
                label = metric.removeprefix('n_').replace('_', ' ')
                costs.append({'CONDITION_NAME': f"{identity} / r{pair['repeat']} / {pair['condition']} / {label}",
                              'COST_VALUE': f'{before:,} to {after:,} ({after - before:+,}, {relative_change(before, after)})'})
    text = text.replace(cost_row, ''.join(fill(cost_row, item) for item in costs) if costs else
                        fill(cost_row, {'CONDITION_NAME': 'No comparison', 'COST_VALUE':
                            'Unknown naming usage; no matched total-cost or savings claim.'
                            if separate and complete and not cost_known else 'Unavailable'}))
    grouped = {}
    for row in rows:
        grouped.setdefault(row.get('case_id', row['case']), []).append(row)
    text = repeat(text, 'case link', [{'CASE_KEY': f'case-{i:03d}', 'CASE_TITLE': case}
                                      for i, case in enumerate(grouped)])
    left, case_template, right = block(text, 'case section')
    sections = []
    for index, (case, case_rows) in enumerate(grouped.items()):
        sample = case_rows[0]
        metadata = manifest.get('inventory', {}).get('cases', {}).get(case, {})
        task = run / 'tasks' / sample['condition'] / sample['case']
        def run_id(row):
            return f"{row.get('block', 'legacy')} / {case} / {row['condition']} / r{row['repeat']}"

        section = saved_runs(case_template, [{'details': row.get('details', []),
            'RUN_LABEL': f"{row.get('block', 'legacy')} / {row['condition']} / repetition {row['repeat']}",
            'RUN_ID': run_id(row), 'EXACT_VARIANT_ID': row['condition'],
            'ROUND_NAME': 'Frozen comparison', 'REPEAT_NUMBER': row['repeat'],
            'RUN_REASON': json.dumps({'status': row['status'], 'prior_attempt': row.get('prior_attempt'),
                'regraded_checks' if 'prior_attempt' in row else 'original_checks': row['display_checks'],
                'error': row.get('error'), 'superseded_scores': row.get('regrades', []),
                'auxiliary': [{k: v for k, v in call.items()
                               if row.get('passed') or k != 'usage'}
                              for call in row.get('auxiliary', [])],
                'cost': row.get('cost') if row.get('passed') else
                        {'status': row.get('cost', {}).get('status', 'unverified')},
                'main_usage': row.get('usage') if row.get('passed') else 'Failure usage stays private'}),
            'RUN_OUTPUT': row['output']} for row in case_rows])
        table_row = '<tr><th scope="row">{{CONDITION_NAME}}</th><td class="num">{{CASE_VALUE}}</td></tr>'
        section = section.replace(table_row, ''.join(fill(table_row, {
            'CONDITION_NAME': f"{row.get('block', 'legacy')} / {row['condition']} / r{row['repeat']}",
            'CASE_VALUE': row['score_label'] + ' ' + json.dumps(row['display_checks'])
                + ('; total cost: ' + row.get('cost', {}).get('status', 'unverified') if separate else '')}) for row in case_rows))
        if '{{PASS_FAIL_OR_INCOMPLETE}}' in section:
            section = repeat_row(section, 'PASS_FAIL_OR_INCOMPLETE', ({
                'RUN_ID': run_id(row),
                'VERSION': row['condition'],
                'PASS_FAIL_OR_INCOMPLETE': verdict(row, verified),
                'EACH_CHECK_AND_OBSERVED_RESULT': '; '.join(
                    f"{d['CHECK_ID']}: {d['CHECK_SCORE']} — {d['CHECK_REASON']}" for d in row['details']),
                'EVIDENCE_LIMIT': row['evidence_limit']} for row in case_rows))
        section = fill(section, {'CASE_KEY': f'case-{index:03d}', 'CASE_TITLE': case,
            'EXACT_REQUIREMENT': 'See the exact request above. The verifier criteria are listed separately under All checks.',
            'LOCAL_VERSION_IDS_AND_CRITERION_DEFINITIONS': 'Each row shows one attempt. A 1 means pass and a 0 means fail.',
            'VERSION_AND_SITUATION': 'Evidence limits', 'EXPECTED_BEHAVIOR': 'All required checks must pass.',
            'OBSERVED_REPLY_AND_REASON': 'See each observation below.',
            'PRACTICAL_CONSEQUENCE': 'Review missing evidence before relying on a result.',
            'CASE_METADATA': json.dumps(metadata.get('coverage', [])),
            'CASE_PURPOSE': ('Provenance: ' + metadata['provenance']
                + '. See the guidance purpose and coverage above. '
                'Only the listed behavior/check links are credited.' if metadata else
                'Historical case; consult its original purpose record.'),
            'CASE_INPUT_LABEL': 'Frozen task', 'CASE_INPUT': (task / 'instruction.md').read_text(),
            'CASE_GRADING': 'Named binary checks. Replays show the prior attempt separately. Native tools, results and verifier observations follow.',
            'CASE_RESULT': 'All planned rows are listed, including incomplete and unstarted rows.',
            'CASE_TABLE_CAPTION': 'Observed grades', 'CASE_METRIC': 'Status and checks'})
        sections.append(section)
    text = left + ''.join(sections) + right
    calibration_file = run / 'calibration.json'
    calibration = json.loads(calibration_file.read_text()) if calibration_file.exists() else None
    calibration_summary = ({'status': calibration.get('status'),
        'inference_calls': calibration.get('inference_calls'),
        'native_startup': calibration.get('native_startup', {}).get('status', 'Unavailable'),
        'native_auxiliary': calibration.get('native_auxiliary', 'Unavailable'),
        'cases': [{'case': item.get('case_id', item['case']), 'observations': item['observations']}
                  for item in calibration['results']], 'error': calibration.get('error')}
        if calibration else 'Unavailable')
    values = {'REPORT_TITLE': 'Native guidance baseline' if baseline else 'Native guidance comparison',
        'TAKEAWAY': ('Complete audited behavioral matrix; total cost unknown. No savings claim.'
            if separate and complete and not cost_known else
            'Complete audited matrix; human review is required.' if complete else
            'Incomplete or unverified evidence: no guidance disposition.'),
        'PURPOSE': ('Observe current behavior only. No ablation, comparison or adoption decision.' if baseline else
                    'Retest linked user workflows with current guidance, one exact removal, and the declared empty control.'),
        'MODEL': json.dumps(manifest.get('roles', {'candidate': {'model': manifest['model'], 'thinking': manifest['thinking']}})),
        'ENVIRONMENT': json.dumps({'source': manifest.get('source_commit'), 'profile': manifest.get('profile'),
                                  'pi': manifest['pi_version'], 'harbor': manifest['harbor_version'],
                                  'max_model_turns': manifest.get('max_turns'),
                                  'task_limits_seconds': task_limits(run, manifest)}),
        'GRADING': 'The task verifier scores each attempt separately against the checks listed below. '
            'The runner does not vote across attempts. Review task-specific judgments separately. '
            'A saved score alone does not prove the requested outcome.',
        'COST_SUMMARY': ('Task validity and cost completeness are separate. Normal naming cancellation can leave '
            'a verified task grade with unknown auxiliary usage, never zero. Unknown usage blocks matched '
            'total-cost and savings claims. Main usage in details is an observed subtotal, not total cost. '
            if separate else 'External naming usage is separate in saved details. ')
            + 'Only matched successful rows are compared. Harbor input includes cache; do not add cache again. '
            'Native summaries are already included in main-process totals. No failure usage is displayed.',
        'COST_CAPTION': ('Successful matched total native usage' if separate and cost_known else
            'No savings claim' if separate or not complete else 'Successful matched main-agent usage'),
        'COST_METRIC': 'Current baseline to alternative (difference, relative change)',
        'RESULTS_SUMMARY': audit_note + ' Passing ablations are valid observations. No automatic removal follows.',
        'RESULTS_CAPTION': 'Every condition and repetition', 'RESULT_METRIC': 'Status and checks',
        'DECISION': 'No automatic disposition. Review complete native evidence and coverage with the parent. '
            'Draft migration remains unadmitted until a complete reviewed pilot and published report are accepted.',
        'SOURCE_NOTE': f"Source {manifest.get('source_commit', 'historical')}; manifest SHA-256 {manifest_hash}; "
            f"template SHA-256 {digest(template)}. Private preview only. The parent owns safe disclosure, static publication, "
            'exact PR-head attestation, publisher receipt, and readable hosted delivery. Provider reasoning is excluded.'}
    values.update(DECISION_IN_WORDS=values['TAKEAWAY'],
                  REQUIRED_THRESHOLD_IN_WORDS='Review all required checks before deciding.',
                  WHAT_THE_EVIDENCE_SHOWS_AND_WHAT_IT_CANNOT_PROVE=audit_note,
                  CASE_CONTEXT_AND_DISAGREEMENT_OR_CORRECTION='The audit verifies records, not the actions they describe.',
                  WHO_AND_RISK='Before changing instructions, check for lost behavior.',
                  NAMED_CONTROL='Matched tasks', HOW_IT_PREVENTS_THE_PROBLEM='keep the requests fixed across versions.')
    values['SOURCE_NOTE'] += ' Verifier calibration: ' + json.dumps(calibration_summary)
    text = fill(text, values)
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)
    if re.search(r'\{\{[A-Z_]+\}\}', text):
        raise ValueError('Unfilled report template slot')
    output.mkdir(parents=True, exist_ok=False)
    file = output / 'report.html'
    file.write_text(text)
    save(output / 'report-receipt.json', {'source_commit': manifest.get('source_commit'),
        'manifest_sha256': manifest_hash, 'template_sha256': digest(template),
        'html_sha256': digest(file), 'audited_complete': complete,
        'cost_status': ('complete' if cost_known else 'unknown') if separate else 'historical main-only',
        'publication': 'not performed'})
    return file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not args.output.resolve().is_relative_to(ROOT / 'tmp'):
        parser.error('Keep private report previews under this checkout tmp/')
    print(render(args.run, args.output.resolve()))


if __name__ == '__main__':
    main()
