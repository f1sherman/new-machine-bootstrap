"""Calibrate staged Python verifiers in disposable networkless containers; no inference."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import shutil
import subprocess

from evals.runner.run import (ROOT, build_runtime, build_task_images, build_sidecar,
                              docker_environment, save, stage, hashes, seal)


def logged(command, file, env, timeout=600):
    with file.open('w') as log:
        subprocess.run(command, env=env, check=True, stdout=log, stderr=subprocess.STDOUT,
                       timeout=timeout)


def image_id(image, env):
    return subprocess.check_output(['docker', 'image', 'inspect', image,
        '--format', '{{.Id}}'], env=env, text=True).strip()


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
    results = {'mode': 'calibration', 'inference_calls': 0, 'results': []}
    save(output / 'calibration.json', results)
    for index, task in enumerate(tasks):
        context = output / 'calibration' / task.name
        context.mkdir(parents=True)
        shutil.copytree(task / 'tests', context / 'tests')
        shutil.copy2(output / 'inputs/infrastructure/evals/runner/calibration.Dockerfile',
                     context / 'Dockerfile')
        image = f"nmb-eval-calibration:{manifest['owner']}-{index}"
        logged(['docker', 'build', '-t', image + '-task', str(task / 'environment')],
               context / 'task-build.log', env)
        logged(['docker', 'build', '--build-arg', 'TASK_IMAGE=' + image + '-task',
                '-t', image, str(context)], context / 'verifier-build.log', env)
        container = f"nmb-calibration-{manifest['owner']}-{index}"
        try:
            logged(['docker', 'run', '--rm', '--name', container,
                    '--label', 'nmb.eval.owner=' + manifest['owner'],
                    '--network', 'none', '--pids-limit', '128',
                    image, 'python3', '/tests/calibrate.py', task.name],
                   context / 'results.json', env, timeout=120)
        finally:
            # Remove only this run's exact container after an interrupted CLI.
            subprocess.run(['docker', 'rm', '-f', container], env=env, timeout=30,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        results['results'].append({'case': task.name,
            'task_image': image_id(image + '-task', env), 'verifier_image': image_id(image, env),
            'observations': json.loads((context / 'results.json').read_text())})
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
        if 'session-naming' in manifest['roles']:
            results['native_auxiliary'] = check_auxiliary(manifest, output)
            if manifest.get('result_contract') == 'task-cost-v1':
                from evals.runner.cancellation import check as check_cancellation
                results['native_cancellation'] = check_cancellation(run, manifest, output)
        for index, task in enumerate(tasks):
            context = output / task.name
            context.mkdir()
            shutil.copytree(task / 'tests', context / 'tests')
            shutil.copy2(run / 'inputs/infrastructure/evals/runner/calibration.Dockerfile',
                         context / 'Dockerfile')
            candidate = f"nmb-eval-task:{manifest['owner']}-{index}"
            if image_id(candidate, env) != manifest['image_pins'][task.name]['candidate']:
                raise ValueError('Calibration task image changed')
            image = f"nmb-eval-calibration:{manifest['owner']}-{index}"
            logged(['docker', 'build', '--build-arg', 'TASK_IMAGE=' + candidate, '-t', image,
                    str(context)], context / 'verifier-build.log', env)
            container = f"nmb-calibration-{manifest['owner']}-{index}"
            try:
                logged(['docker', 'run', '--rm', '--name', container,
                    '--label', 'nmb.eval.owner=' + manifest['owner'], '--network', 'none',
                    '--pids-limit', '128', image, 'python3', '/tests/calibrate.py', task.name],
                    context / 'results.json', env, timeout=120)
            finally:
                subprocess.run(['docker', 'rm', '-f', container], env=env, timeout=30,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            results['results'].append({'case': task.name, **manifest['aliases'][task.name],
                'candidate_image': image_id(candidate, env), 'verifier_image': image_id(image, env),
                'observations': json.loads((context / 'results.json').read_text())})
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
