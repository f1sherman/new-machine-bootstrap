"""Calibrate staged Python verifiers in disposable networkless containers; no inference."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess

from evals.runner.run import (ROOT, build_runtime, build_task_images, build_sidecar,
                              docker_environment, save, stage, hashes, seal)


def calibrate_task(task, context, project, env):
    context.mkdir(parents=True)
    compose = ['docker', 'compose', '-p', project, '-f', str(task / 'tests/docker-compose.yaml')]
    result = context / 'results.json'
    with (context / 'compose.log').open('w') as log, result.open('w') as stdout:
        try:
            subprocess.run([*compose, 'run', '--rm', '-T', 'main', 'python3',
                            '/tests/calibrate.py', task.name], env=env, check=True,
                           stdout=stdout, stderr=log, timeout=120)
        finally:
            subprocess.run([*compose, 'down', '--volumes', '--remove-orphans'],
                           env=env, check=True, stdout=log, stderr=log, timeout=45)
    return json.loads(result.read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument('--study', type=Path)
    selection.add_argument('--plan', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--stock', action='store_true', help='Calibrate a stock-only study')
    args = parser.parse_args()
    if args.stock and args.plan:
        parser.error('--stock requires --study')
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'tmp'):
        parser.error("Keep calibration under this checkout's ignored tmp/")
    if args.plan:
        calibrate_plan(args.plan.resolve(), output)
        return
    output.mkdir(parents=True, exist_ok=False)
    # Staging freezes the same task assembly as live execution. This model label
    # only satisfies the staging schema; calibration never starts an agent.
    condition = 'stock' if args.stock else 'current'
    manifest = stage(args.study.resolve(), output, 'openai/calibration', 1,
                     conditions=(condition,))
    tasks = sorted((output / 'tasks' / condition).iterdir())
    for task in tasks:
        if not (task / 'tests/calibrate.py').is_file():
            raise ValueError('Supply tests/calibrate.py for ' + task.name)
    env = docker_environment()
    build_runtime(output, manifest, env)
    build_task_images(output, manifest, env)
    results = {'mode': 'calibration', 'inference_calls': 0, 'results': []}
    save(output / 'calibration.json', results)
    for index, task in enumerate(tasks):
        context = output / 'calibration' / task.name
        project = f"nmb-calibration-{manifest['owner']}-{index}"
        pins = manifest['image_pins'][task.name]
        results['results'].append({'case': task.name, 'task_image': pins['candidate'],
            'verifier_image': pins['verifier'], 'observations': calibrate_task(task, context, project, env)})
        save(output / 'calibration.json', results)
        print('Calibrated ' + task.name, flush=True)
    print(f"Calibrated {len(tasks)} tasks without inference at {output}")


def calibrate_plan(plan, output):
    from evals.runner.suite import validate_frozen, same_controller
    run = plan.parent
    if plan.name != 'manifest.json' or not run.is_relative_to(ROOT / 'tmp'):
        raise ValueError('Calibrate a frozen manifest under this checkout tmp/')
    manifest = json.loads(plan.read_text())
    validate_frozen(run, manifest)
    same_controller(run)
    if importlib.metadata.version('harbor') != manifest['harbor_version']:
        raise ValueError('Installed Harbor differs from the frozen version')
    if (run / 'calibration.json').exists() or (run / 'jobs').exists():
        raise ValueError('Plan already calibrated or started; preserve the realization')
    tasks = sorted((run / 'tasks/current').iterdir())
    for task in tasks:
        if not (task / 'tests/calibrate.py').is_file():
            raise ValueError('Supply actual grader calibration for ' + task.name)
    output.mkdir(parents=True, exist_ok=False)
    env = docker_environment()
    results = {'mode': 'suite-calibration', 'status': 'incomplete', 'inference_calls': 0,
               'results': [], 'logs': str(output.relative_to(ROOT))}
    save(run / 'calibration.json', results)
    try:
        build_runtime(run, manifest, env)
        build_task_images(run, manifest, env)
        build_sidecar(run, manifest, env)
        from evals.runner.startup import check, check_auxiliary
        results['native_startup'] = check(run, manifest, output)
        results['native_auxiliary'] = check_auxiliary(manifest, output)
        if manifest.get('result_contract') == 'task-cost-v1':
            from evals.runner.cancellation import check as check_cancellation
            results['native_cancellation'] = check_cancellation(run, manifest, output)
        for index, task in enumerate(tasks):
            context = output / task.name
            project = f"nmb-calibration-{manifest['owner']}-{index}"
            pins = manifest['image_pins'][task.name]
            results['results'].append({'case': task.name, **manifest['aliases'][task.name],
                'candidate_image': pins['candidate'], 'verifier_image': pins['verifier'],
                'observations': calibrate_task(task, context, project, env)})
        results.update(status='complete', input_hashes=manifest['input_hashes'],
                       task_hashes=manifest['task_hashes'])
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        results['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        results['evidence_hashes'] = hashes(output)
        shutil.copytree(output, run / 'calibration-evidence')
        save(plan, manifest)
        save(run / 'calibration.json', results)
        save(output / 'calibration.json', results)
        seal(run)
    print(f'Calibrated {len(tasks)} suite tasks without inference at {output}')


if __name__ == '__main__':
    main()
