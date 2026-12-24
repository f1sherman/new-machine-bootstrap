"""Stage one HTML companion with the unchanged native PR draft workflow."""
import argparse
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WORKFLOW = HERE.parent / 'html-report'
SKILL = Path('roles/common/files/config/skills/common/eval-design')
BASE = 'b105f9918dd576602f4069dda23f0671bc17767c'
CALIBRATION_TEMPLATE_REF = 'f14adf5e22e26ce66f98dfedce5f2c26ed3d5cb3'


def blob(path, ref=BASE):
    return subprocess.check_output(['git', '-C', ROOT, 'show', f'{ref}:{path}'])


def variant(name):
    path = SKILL / 'report-template.html'
    prior = blob(path).decode()
    if name == 'prior':
        return prior.encode()
    if name == 'empty':
        return b''
    page = (ROOT / path).read_text()

    def restore(start, end, old_start=None, old_end=None):
        nonlocal page
        old = prior.index(old_start or start)
        new = page.index(start)
        page = page[:new] + prior[old:prior.index(old_end or end, old)] + page[page.index(end, new):]

    if name == 'decision':
        restore('<h1>', '<nav aria-label="Report sections">')
        restore('<h3>Purpose', '<h3>How cases were judged', old_end='<h3>Structure')
    elif name == 'comparison':
        restore('<h3>How cases were judged', '<h3 id="results">', old_start='<h3>Structure')
        restore('<h4>Grader errors', '<p>{{GRADER_ERRORS}}')
    elif name == 'case':
        restore('<h3 id="next-steps">', '<!-- Repeat for each distinct failure')
        restore('<!-- Repeat case section -->', '<!-- End case section -->')
        restore('<footer>', '</footer>')
    return page.encode()


def prepare(out, page, fixtures):
    out.mkdir(parents=True)
    template = out / 'template'
    shutil.copytree(WORKFLOW / 'template', template, ignore=shutil.ignore_patterns('__pycache__'))
    # Docker copies this file as root. The worker must be able to read it even
    # when the controller checkout has a private umask.
    (template / 'environment/AGENTS.md').chmod(0o644)
    context = template / 'environment/context'
    skill = context / 'skills/eval-design'
    skill.mkdir(parents=True)
    (context / 'AGENTS.md').write_bytes(blob('roles/common/files/pi/AGENTS.md.d/00-base.md'))
    (skill / 'report-template.md').write_bytes(blob(SKILL / 'report-template.md'))
    (skill / 'report-template.html').write_bytes(page)
    (template / 'tests/fixed-shell.html').write_bytes(
        blob(SKILL / 'report-template.html', CALIBRATION_TEMPLATE_REF))
    (out / 'guidance').mkdir()
    (out / 'guidance/skill.md').write_bytes(blob(SKILL / 'SKILL.md'))
    for case in sorted(fixtures.glob('*.json')):
        dest = out / 'cases' / case.stem / 'environment'
        dest.mkdir(parents=True)
        shutil.copyfile(case, dest / 'evidence.json')
    (out / 'study.toml').write_text('''schema_version = 1
guidance_dir = "guidance"
fragment = "skill.md"
guidance_target = "skills/eval-design/SKILL.md"
tasks = "cases"
template = "template"
''')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--confirmation', action='store_true')
    parser.add_argument('--rates', action='store_true', help='Use the fresh rate comparison cases')
    parser.add_argument('--variant', default='prior',
                        choices=['prior', 'full', 'decision', 'comparison', 'case', 'empty'])
    parser.add_argument('--engineering', action='store_true', help='Validate on both engineering cases')
    args = parser.parse_args()
    if args.engineering:
        if args.rates or args.confirmation:
            parser.error('--engineering is separate from the selection and confirmation cases')
        fixtures = HERE / 'engineering'
    else:
        fixtures = (HERE / 'rates' if args.rates else HERE) / ('confirmation' if args.confirmation else 'selection')
    prepare(args.output, variant(args.variant), fixtures)
