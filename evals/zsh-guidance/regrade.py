"""Regrade saved answers with the current verifier; keep original scores.

Usage (from the repository root):
  python3 evals/zsh-guidance/regrade.py OUT.json CALIBRATION_DIR... -- RUN_DIR...
Each CALIBRATION_DIR comes from `evals.runner.calibrate` for the current
studies and supplies one verifier image per case. For every row in each
RUN_DIR/report.json, the saved final answer is graded again inside that
case's verifier image (no network, no model call). OUT.json maps
RUN_DIR -> evidence path -> {"original": ..., "regraded": ...}.
"""
import glob
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
RUNNER = '''
import json, sys
sys.path.insert(0, '/tests')
from command_sandbox import protect_verifier
protect_verifier()
import verify
case = json.load(open('/tests/case.json'))
out = []
for response in json.load(sys.stdin):
    out.append(verify.grade(response, case)['checks'])
print(json.dumps(out))
'''


def final_answer(directory):
    files = glob.glob(str(directory / 'artifacts/**/*.jsonl'), recursive=True)
    text = ''
    for line in open(files[0]):
        event = json.loads(line)
        if event.get('type') == 'message' and event['message']['role'] == 'assistant':
            parts = [p['text'] for p in event['message']['content'] if p['type'] == 'text']
            if parts:
                text = ''.join(parts)
    return text


def main():
    args = sys.argv[1:]
    out = Path(args[0])
    split = args.index('--')
    images = {}
    for directory in args[1:split]:
        for result in json.loads((ROOT / directory / 'calibration.json').read_text())['results']:
            images[result['case']] = result['verifier_image']
    regraded = {}
    for run in args[split + 1:]:
        run_dir = ROOT / run
        rows = json.loads((run_dir / 'report.json').read_text())['results']
        by_case = {}
        for row in rows:
            by_case.setdefault(row['case'], []).append(row)
        regraded[run] = {}
        for case, items in by_case.items():
            answers = [final_answer(run_dir / row['evidence']) for row in items]
            done = subprocess.run(
                ['docker', 'run', '--rm', '-i', '--network', 'none', '--pids-limit', '128',
                 images[case], 'python3', '-c', RUNNER],
                input=json.dumps(answers), capture_output=True, text=True, check=True)
            for row, checks in zip(items, json.loads(done.stdout.strip().splitlines()[-1])):
                regraded[run][row['evidence']] = {
                    'original': row['checks'], 'regraded': {k: int(v) for k, v in checks.items()}}
            print(run, case, len(items), flush=True)
    out.write_text(json.dumps(regraded, indent=1) + '\n')


if __name__ == '__main__':
    main()
