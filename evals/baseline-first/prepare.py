"""Generate an ordinary shared-runner study from exact production skill bytes."""
import argparse
import json
from pathlib import Path
import subprocess

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parent.parent
SKILL = 'roles/common/files/config/skills/common/eval-design/SKILL.md'
BASE = '0083d565c41f6192a308df04a87a9a81658a5bec'
MARK = b'## 2. Run the real workflow\n'

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path)
parser.add_argument('--revised', action='store_true')
parser.add_argument('--suite', choices=('tasks', 'existing-cases', 'review', 'review-order'), default='tasks')
args = parser.parse_args()
args.output.mkdir(parents=True)
base = subprocess.check_output(['git', '-C', ROOT, 'show', f'{BASE}:{SKILL}'])
head, tail = base.split(MARK)
selected = base
if args.revised:
    selected = (ROOT / SKILL).read_bytes()
    assert selected.startswith(head) and selected.endswith(MARK + tail)
    fragment = selected[len(head):-len(MARK + tail)]
    assert fragment.strip(), 'No rule was added'
    parts = {'00-skill.blank.md': head, '01-rule.blank.md': fragment, '02-skill.md': MARK + tail}
    target = '01-rule.blank.md'
else:
    parts = {'00-skill.md': base}
    target = '00-skill.md'
for name, part in parts.items():
    (args.output / name).write_bytes(part)
assembled = args.output / 'assembled.txt'
assembled.write_bytes(selected)
subprocess.run([ROOT / 'bin/assemble-guidance', '--check', args.output, assembled], check=True)
assembled.unlink()
base_rules = ROOT / 'roles/common/files/pi/base-fragments/08-prompt-evaluation.md'
report_template = (ROOT / SKILL).with_name('report-template.md')
assets = [(base_rules, 'environment/AGENTS.md'),
          (report_template, 'environment/report-template.md')]
if args.suite in {'review', 'review-order'}:
    assets.extend((PACKAGE / 'review-checks' / name, f'tests/{name}')
                  for name in ('verify.py', 'calibrate.py'))

study = f'''schema_version = 1
guidance_dir = "."
fragment = "{target}"
guidance_target = "skills/eval-design/SKILL.md"
tasks = {json.dumps(str(PACKAGE / args.suite))}
template = {json.dumps(str(PACKAGE / 'fixture'))}
'''
for source, destination in assets:
    study += (f'\n[[assets]]\nsource = {json.dumps(str(source))}\n'
              f'destination = {json.dumps(destination)}\n')
(args.output / 'study.toml').write_text(study)
