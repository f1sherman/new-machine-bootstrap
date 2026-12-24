"""Regrade a sealed native prefix in a new plan. Never launch a candidate here."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess
import sys

from evals.runner import run, suite


def load(path):
    return json.loads(path.read_text())


def compatible(old, new):
    # Controller and verifier repairs are allowed. Candidate inputs are not.
    for key in ('schema_version', 'result_contract', 'selection', 'matrix', 'roles', 'max_turns',
                'pi_mode', 'pi_version', 'harbor_version', 'profile', 'blocks', 'bundles',
                'inference_host', 'image_pins', 'runtime_image', 'base_runtime_image',
                'sidecar_image', 'restrictions_sha256'):
        if old[key] != new[key]:
            raise ValueError('Continuation changes frozen ' + key)
    for key in ('task_hashes', 'input_hashes', 'input_modes'):
        def candidate(data):
            return {path: value for path, value in data[key].items() if
                    (key == 'task_hashes' and '/tests/' not in path and not path.endswith('/environment/Dockerfile')) or
                    (path.startswith('assembled-tasks/') and '/tests/' not in path) or
                    path.startswith(('blocks/', 'profile-context/', 'harbor-sidecar/',
                                     'infrastructure/evals/harbor/')) or
                    path in ('infrastructure/evals/runner/agent.py', 'infrastructure/evals/runner/pi_rpc.py',
                             'infrastructure/evals/runner/environment.py', 'infrastructure/evals/runner/cancellation.py')}
        if candidate(old) != candidate(new):
            raise ValueError('Continuation changes candidate ' + key)


def prefix(prior, output, manifest):
    try:
        run.audit(prior)
    except run.IncompleteRun:
        pass
    else:
        raise ValueError('Completed plans cannot continue')
    old = load(prior / 'approved-manifest.json')
    if old.get('result_contract') != 'task-cost-v1' or (prior / 'setup-recovery.json').exists():
        raise ValueError('Continuation requires native task-cost evidence, not setup recovery')
    compatible(old, manifest)
    for name in old['task_hashes']:
        if name.endswith('/environment/Dockerfile'):
            def normalized(root, plan):
                text = (root / 'tasks' / name).read_text()
                return text.replace('FROM ' + plan['runtime_tag'] + '\n', 'FROM nmb-eval-runtime\n', 1)
            if normalized(prior, old) != normalized(output, manifest):
                raise ValueError('Continuation changes task Dockerfile')
    report = load(prior / 'report.json')
    rows = report['results'] + report['errors']
    if not 0 < len(rows) < len(old['matrix']) or len(report['errors']) > 1:
        raise ValueError('Expected a nonempty, unfinished prefix')
    receipts = load(prior / 'receipts.json')
    if 'artifact-layout.json' not in receipts:
        raise ValueError('Prior run lacks sealed artifact modes and directories')
    if any(name not in receipts for name in ('report.json', 'approval.json', 'approved-manifest.json')):
        raise ValueError('Missing prior approval or report receipt')
    expected = {f'run-{i}-{old["owner"][:8]}' for i in range(len(rows))}
    if {job.name for job in (prior / 'jobs').iterdir()} != expected:
        raise ValueError('Prior jobs do not match the recorded prefix')
    for i, row in enumerate(rows):
        planned = old['matrix'][i]
        job = prior / 'jobs' / f'run-{i}-{old["owner"][:8]}'
        if not planned.items() <= row.items() or row.get('job_name', job.name) != job.name:
            raise ValueError('Out-of-order prior trial')
        for file in job.rglob('*'):
            if file.is_symlink() or file.is_file() and str(file.relative_to(prior)) not in receipts:
                raise ValueError('Unsealed prior job evidence')
        trials = [f for f in job.glob('*/result.json') if load(f).get('task_name')]
        if len(trials) != 1:
            raise ValueError('Cannot regrade an interrupted or ambiguous attempt')
        trial = trials[0].parent
        result = load(trials[0])
        if result['task_name'] != planned['case']:
            raise ValueError('Prior task identity mismatch')
        # The sealed Harbor URI anchors the exclusive claim to the original
        # directory. Copies remain auditable but cannot authorize more draws.
        if result.get('trial_uri') != trial.as_uri():
            raise ValueError('Continue only from the original recorded Harbor location')
        failure = result.get('exception_info')
        if i >= len(report['results']):
            verifier_refusal = failure and row.get('error') == 'ValueError: Harbor trial failed; inspect ' + str(trials[0])
            case = manifest['inventory']['cases'][planned['case_id']]
            disabled_naming = (not failure and row.get('error') == 'ValueError: Missing native session-naming evidence'
                               and case.get('session_naming') == 'disabled-in-bb'
                               and result.get('verifier_result', {}).get('rewards'))
            if not (verifier_refusal or disabled_naming):
                raise ValueError('Controller or infrastructure failure cannot continue')
        if failure:
            assessment = trial / 'verifier/assessment.json'
            record = load(assessment)
            tests = Path('tasks') / planned['condition'] / planned['case'] / 'tests'
            legacy = output / tests / 'legacy-ungraded.json'
            reviewed = legacy.is_file() and load(legacy).get(result['id']) == {
                'assessment_sha256': run.digest(assessment), 'reason': record.get('incomplete'),
                'verifier_sha256': run.digest(prior / tests / 'verify.py')}
            if (failure['exception_type'] != 'RewardFileNotFoundError' or not record.get('incomplete')
                    or result.get('verifier_result') is not None or 'checks' in record
                    or not (record.get('status') == 'ungraded' or reviewed)):
                raise ValueError('Only a captured verifier refusal can be regraded')
        run.check_image_proof(trial, old['image_pins'][planned['case']], old['sidecar_image'])
        yield trial


def prepare(prior, output):
    prior, output = prior.resolve(), output.resolve()
    if not all(path.is_relative_to(run.ROOT / 'tmp') for path in (prior, output)) or prior == output:
        raise ValueError('Use distinct plans in this checkout tmp/')
    manifest = load(output / 'manifest.json')
    if importlib.metadata.version('harbor') != run.HARBOR_VERSION or manifest['harbor_version'] != run.HARBOR_VERSION:
        raise ValueError('Replay requires the calibrated Harbor version')
    suite.validate_frozen(output, manifest)
    suite.same_controller(output)
    if (output / 'approval.json').exists() or load(output / 'report.json') != {'results': [], 'errors': []}:
        raise ValueError('Target plan already started')
    if (prior / 'continuation-claim.json').exists():
        raise ValueError('A successor has already claimed this source')
    receipt = run.digest(prior / 'receipts.json')
    trials = list(prefix(prior, output, manifest))
    jobs = output / 'jobs'
    jobs.mkdir()
    records = []
    prior_report = load(prior / 'report.json')
    previous_rows = prior_report['results'] + prior_report['errors']
    prior_file = prior / 'continuation.json'
    inherited = load(prior_file)['records'] if prior_file.exists() else []
    for index, source in enumerate(trials):
        row = manifest['matrix'][index]
        task = output / 'tasks' / row['condition'] / row['case']
        job = jobs / f'run-{index}-{manifest["owner"][:8]}'
        pins = manifest['image_pins'][row['case']]
        env = run.docker_environment() | {'PYTHONPATH': str(output / 'inputs/infrastructure'),
            'PYTHONDONTWRITEBYTECODE': '1', 'NMB_EVAL_IMAGE_PINS': json.dumps(pins),
            'NMB_EVAL_SIDECAR_IMAGE': manifest['sidecar_image']}
        try:
            with (output / f'regrade-{index}.log').open('x') as log:
                run.run_harbor([str(Path(sys.executable).parent / 'harbor'), 'trials', 'regrade', str(source),
                    '--task-path', str(task), '--env', run.PINNED_ENVIRONMENT, '--trials-dir', str(job),
                    '--trial-name', 'regrade'], env, log, timeout=180)
        except BaseException:
            run.stop_trial_containers(job, env)
            raise
        trial = job / 'regrade'
        original, replay = load(source / 'result.json'), load(trial / 'result.json')
        link = replay['config']['source_trial']
        if (link['action'] != 'regrade' or link['trial_id'] != original['id']
                or original['agent_result'] != replay['agent_result']
                or run.artifact_layout(source) != run.artifact_layout(trial)
                or any(run.hashes(source / folder) != run.hashes(trial / folder)
                       for folder in ('agent', 'artifacts'))):
            raise ValueError('Regrade differs from captured candidate evidence')
        shutil.copy2(source / 'candidate-image.json', trial / 'candidate-image.json')
        result = run.collect(job, row, pins, manifest['sidecar_image'])
        if result['status'] != 'complete':
            raise ValueError('Resolve the existing grading gap before approval')
        previous = previous_rows[index]
        history = inherited[index]['history'] if index < len(inherited) else []
        grade = {'trial_id': original['id'], 'rewards': original.get('verifier_result'),
                 'exception': (original.get('exception_info') or {}).get('exception_type'),
                 'status': previous['status'], 'error': previous.get('error')}
        records.append({'history': [*history, grade], 'regrade_trial': replay['id'],
                        'regrade': result, 'files': run.hashes(job), 'layout': run.artifact_layout(job)})
    if run.digest(prior / 'receipts.json') != receipt or list(prefix(prior, output, manifest)) != trials:
        raise ValueError('Prior trials changed during replay')
    run.save(output / 'continuation.json', {'prior': str(prior), 'receipts_sha256': receipt,
        'manifest_sha256': run.digest(output / 'manifest.json'), 'records': records})
    print('Review continuation SHA-256', run.digest(output / 'continuation.json'),
          'unstarted draws', len(manifest['matrix']) - len(records))


def carried(output, manifest, approval, *, before_launch=False):
    file = output / 'continuation.json'
    expected = approval.get('continuation_sha256')
    if not file.exists() and not expected:
        return []
    if not expected or run.digest(file) != expected:
        raise ValueError('Continuation is not bound to the approval')
    evidence = load(file)
    if evidence['manifest_sha256'] != approval['manifest_sha256']:
        raise ValueError('Continuation manifest changed')
    records = evidence['records']
    if not 0 < len(records) < len(manifest['matrix']):
        raise ValueError('Invalid continuation length')
    results = []
    for index, record in enumerate(records):
        row = manifest['matrix'][index]
        job = output / 'jobs' / f'run-{index}-{manifest["owner"][:8]}'
        if 'history' in record:
            replay = load(job / 'regrade/result.json')
            if (run.artifact_layout(job) != record['layout'] or replay['id'] != record['regrade_trial']
                    or replay['config']['source_trial']['trial_id'] != record['history'][-1]['trial_id']):
                raise ValueError('Regraded layout or trial identity changed')
        elif before_launch:
            raise ValueError('Cannot launch from an unsealed legacy regrade')
        if run.hashes(job) != record['files']:
            raise ValueError('Regraded evidence changed')
        actual = run.collect(job, row, manifest['image_pins'][row['case']], manifest['sidecar_image'])
        if actual != record['regrade']:
            raise ValueError('Regrade result changed')
        results.append(actual)
    if before_launch:
        prior = Path(evidence['prior']).resolve()
        if not prior.is_relative_to(run.ROOT / 'tmp') or run.digest(prior / 'receipts.json') != evidence['receipts_sha256']:
            raise ValueError('Continuation source changed')
        trials = list(prefix(prior, output, manifest))
        if [load(t / 'result.json')['id'] for t in trials] != [r['history'][-1]['trial_id'] for r in records]:
            raise ValueError('Prior attempts changed')
        if {p.name for p in (output / 'jobs').iterdir()} != {f'run-{i}-{manifest["owner"][:8]}' for i in range(len(records))}:
            raise ValueError('Unexpected job in continuation')
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior', required=True, type=Path)
    parser.add_argument('--plan', required=True, type=Path)
    args = parser.parse_args()
    prepare(args.prior, args.plan)
