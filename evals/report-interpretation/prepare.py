"""Prepare matched HTML companions for the shared runner. No inference."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HTML = HERE.parent / 'html-report'
SKILL = ROOT / 'roles/common/files/config/skills/common/eval-design'
PRIOR_SHA = 'df2372520d36c6306c3bca1c11a317ee32e54d7c10606d7885bc08ba78010a62'


def prior(page):
    # Preserve the reviewed screenshot-era template even after a squash merge.
    start = page.index('<!-- Name the measures')
    end = page.index('<h4>Grader errors')
    old = page[:start] + '''<thead><tr><th scope="col">Condition</th><th scope="col">{{RESULT_METRIC}}</th></tr></thead>
<tbody>
<tr><th scope="row">{{CONDITION_NAME}}</th><td class="num">{{RESULT_VALUE}}</td></tr>
</tbody>
</table>
</div>
<h4>What the results mean</h4>
<!-- Give counts and denominators by condition. Mark untested areas explicitly. -->
<ul>
<li><strong>Outcome quality:</strong> {{OUTCOME_RESULTS}}</li>
<li><strong>Protocol:</strong> {{PROTOCOL_RESULTS}}</li>
<li><strong>Safety:</strong> {{SAFETY_RESULTS}}</li>
</ul>
''' + page[end:]
    if sha256(old.encode()).hexdigest() != PRIOR_SHA:
        raise ValueError('Prior template changed; use the frozen study checkout')
    return old


def prepare(output, confirmation):
    output.mkdir(parents=True)
    template = output / 'template'
    shutil.copytree(HTML / 'template', template, ignore=shutil.ignore_patterns('__pycache__'))
    context = template / 'environment/context'
    skill = context / 'skills/eval-design'
    skill.mkdir(parents=True)
    shutil.copy2(SKILL / 'report-template.md', skill)
    shutil.copy2(ROOT / 'roles/common/files/pi/AGENTS.md.d/00-base.md', context / 'AGENTS.md')
    (output / 'guidance').mkdir()
    shutil.copy2(SKILL / 'SKILL.md', output / 'guidance/skill.md')
    # The structural verifier uses only the shared CSS and landmarks. Keep its
    # original reference for its calibration renderer, identical in every arm.
    reference = subprocess.check_output(['git', '-C', ROOT, 'show',
        f'f14adf5e22e26ce66f98dfedce5f2c26ed3d5cb3:{SKILL.relative_to(ROOT)}/report-template.html'])
    (template / 'tests/fixed-shell.html').write_bytes(reference)
    cases = ([HTML / 'cases/confirmation/workshop-queue.json'] if confirmation else
             [HERE / 'dispatch.json', HTML / 'cases/development/returns-desk.json'])
    for case in cases:
        dest = output / 'cases' / case.stem / 'environment'
        dest.mkdir(parents=True)
        shutil.copy2(case, dest / 'evidence.json')

    page = subprocess.check_output(['git', '-C', ROOT, 'show',
        f'b105f9918dd576602f4069dda23f0671bc17767c:{SKILL.relative_to(ROOT)}/report-template.html'], text=True)
    start = page.index('<h4>Grader errors')
    candidate = page[:start] + (HERE / 'findings.html').read_text() + page[start:]
    arms = {'prior': prior(page), 'revised': candidate}
    if not confirmation:
        arms.update(without=page, empty='')
    for name, body in arms.items():
        (output / f'{name}.html').write_text(body)
        (output / f'{name}.toml').write_text(f'''schema_version = 1
guidance_dir = "guidance"
fragment = "skill.md"
guidance_target = "skills/eval-design/SKILL.md"
tasks = "cases"
template = "template"
[[assets]]
source = "{name}.html"
destination = "environment/context/skills/eval-design/report-template.html"
''')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--confirmation', action='store_true')
    args = parser.parse_args()
    prepare(args.output, args.confirmation)
