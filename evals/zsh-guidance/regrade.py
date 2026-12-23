"""Regrade recorded trials with Harbor. Never extract or regenerate answers.

Run in the pinned Harbor environment from the repository root:
  python evals/zsh-guidance/regrade.py OUT CALIBRATION_DIR... -- RUN_DIR...
"""
import json
from pathlib import Path
import subprocess
import sys


def main():
    out = Path(sys.argv[1])
    split = sys.argv.index('--')
    tasks = {}
    for directory in sys.argv[2:split]:
        for task in (Path(directory) / 'tasks/current').iterdir():
            if task.name in tasks:
                raise SystemExit(f'Duplicate verifier for {task.name}')
            tasks[task.name] = task
    out.mkdir(parents=True, exist_ok=False)
    for directory in sys.argv[split + 1:]:
        run = Path(directory)
        for row in json.loads((run / 'report.json').read_text())['results']:
            trial = run / row['evidence']
            subprocess.run([
                'harbor', 'trials', 'regrade', str(trial), '--task-path', str(tasks[row['case']]),
                '--trials-dir', str(out / trial.resolve().relative_to(Path.cwd()).parent),
                '--trial-name', trial.name,
            ], check=True)


if __name__ == '__main__':
    main()
