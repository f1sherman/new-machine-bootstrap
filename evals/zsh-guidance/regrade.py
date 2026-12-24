"""Regrade recorded trials with Harbor. Never extract or regenerate answers.

Run in the pinned Harbor environment from the repository root:
  python evals/zsh-guidance/regrade.py OUT CALIBRATION_DIR... -- RUN_DIR...
"""
import json
from pathlib import Path
import subprocess
import sys


def verifier_key(directory, case):
    # Frozen inputs exist even for runs that only staged the without condition.
    tests = directory / 'inputs/tasks' / case / 'tests'
    if not tests.is_dir():
        raise SystemExit(f'Missing frozen task: {tests}')
    study = 'fresh' if (tests / 'fresh_cases.py').is_file() else 'native'
    return study, case


def main():
    out = Path(sys.argv[1])
    split = sys.argv.index('--')
    tasks = {}
    for directory in sys.argv[2:split]:
        for task in (Path(directory) / 'tasks/current').iterdir():
            key = verifier_key(Path(directory), task.name)
            if key in tasks:
                raise SystemExit(f'Duplicate verifier for {key}')
            tasks[key] = task
    out.mkdir(parents=True, exist_ok=False)
    for directory in sys.argv[split + 1:]:
        run = Path(directory)
        for row in json.loads((run / 'report.json').read_text())['results']:
            trial = run / row['evidence']
            key = verifier_key(run, row['case'])
            if key not in tasks:
                raise SystemExit(f'Missing verifier for {key}')
            subprocess.run([
                'harbor', 'trials', 'regrade', str(trial), '--task-path', str(tasks[key]),
                '--trials-dir', str(out / trial.resolve().relative_to(Path.cwd()).parent),
                '--trial-name', trial.name,
            ], check=True)


if __name__ == '__main__':
    main()
