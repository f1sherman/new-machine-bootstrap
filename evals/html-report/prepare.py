"""Materialize outcome-neutral Harbor tasks and pin the external shell by content."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parents[1]
SKILL_PATH = 'roles/common/files/config/skills/common/eval-design'
BASE_REF = '76f7fedf7f5f3e53ad093b1265ea05a8354639db'
DEPLOYED = '5860be97faa8f26ae377d7df5617da24764f92b6'
SKILL_SHA = 'e1caba82047cac6acbdbc534501d0a3cce6fb0c476f55420a2de723343c0f6b8'
# Lane 1 owns this artifact. Use its commit until an identical blob is on main.
SHELL_REF = '3f5dd67e676c2f691601ae553c42d5f562e6e61e'
SHELL_SHA = '106888f18c61b0a2759728c5d113f3e8d5aac2aa4eb680a02769af91e5f3f060'


def git_blob(ref, path):
    if not re.fullmatch(r'[0-9a-f]{40}', ref):
        raise ValueError('Use a full Git commit for frozen inputs')
    return subprocess.check_output(['git', '-C', ROOT, '--no-replace-objects',
                                    'show', f'{ref}:{path}'])


def digest(value):
    return sha256(value).hexdigest()


def checked(value, expected):
    if digest(value) != expected:
        raise ValueError('Frozen source bytes do not match the approved digest')
    return value


def write_study(folder, name, fragment):
    (folder / f'{name}.toml').write_text(
        f'schema_version = 1\nguidance_dir = "{name}"\nfragment = "{fragment}"\n'
        'guidance_target = "skills/eval-design/SKILL.md"\n'
        'tasks = "cases"\ntemplate = "template"\n')


def prepare(folder, group, shell_ref, historical):
    shell = checked(git_blob(shell_ref, f'{SKILL_PATH}/report-template.html'), SHELL_SHA)
    # The deployed commit was on a topic branch. Reconstruct its one differing
    # paragraph from the permanent base so the suite survives branch retirement.
    baseline = checked(re.sub(
        rb'(?s)Use the latest Sol.*?(?=\nconfiguration and frozen evidence\.)',
        ('Match each role’s production model and effort, including judge calibration. Deterministic\n'
         'checks use code and no model. Before launch, resolve each model to an exact provider/model ID. '
         'Pin the ID and effort separately for each role in commands,').encode(),
        git_blob(BASE_REF, f'{SKILL_PATH}/SKILL.md'), count=1), SKILL_SHA)
    markdown = git_blob(BASE_REF, f'{SKILL_PATH}/report-template.md')
    global_guidance = git_blob(BASE_REF, 'roles/common/files/pi/AGENTS.md.d/00-base.md')
    folder.mkdir(parents=True)
    template = folder / 'template'
    shutil.copytree(PACKAGE / 'template', template, ignore=shutil.ignore_patterns('__pycache__'))
    context = template / 'environment/context'
    skill = context / 'skills/eval-design'
    skill.mkdir(parents=True)
    (context / 'AGENTS.md').write_bytes(global_guidance)
    (skill / 'report-template.md').write_bytes(markdown)
    if not historical:
        (skill / 'report-template.html').write_bytes(shell)
    (template / 'tests/fixed-shell.html').write_bytes(shell)
    (folder / 'prior').mkdir()
    (folder / 'prior/skill.md').write_bytes(baseline)
    write_study(folder, 'prior', 'skill.md')
    cases = sorted((PACKAGE / 'cases' / group).glob('*.json'))
    if not cases:
        raise ValueError(f'No task fixtures for {group}')
    for source in cases:
        destination = folder / 'cases' / source.stem / 'environment'
        destination.mkdir(parents=True)
        shutil.copy2(source, destination / 'evidence.json')
    (folder / 'provenance.json').write_text(json.dumps({
        'deployed_commit': DEPLOYED, 'skill_sha256': SKILL_SHA,
        'markdown_sha256': digest(markdown), 'global_guidance_sha256': digest(global_guidance),
        'shell_commit': shell_ref, 'shell_sha256': SHELL_SHA, 'shell_present': not historical,
        'case_group': group, 'case_sha256': {source.stem: digest(source.read_bytes()) for source in cases},
    }, indent=2) + '\n')


def freeze_revision(folder, skill_source):
    # Replace only the reporting block in the exact deployed skill. The
    # repository source can have unrelated model-role wording.
    baseline = (folder / 'prior/skill.md').read_text()
    pattern = r'(?s)\n\n(?:Use the \[report template\]|Build every eval report).*?(?=\n\nShow compact results)'
    old, new = (re.search(pattern, skill).group() for skill in (baseline, skill_source))
    prefix, preview = new.strip().split('\n\nSave a filled, standalone HTML preview', 1)
    before, after = baseline.split(old, 1)
    preview = 'Save a filled, standalone HTML preview' + preview
    folder_guidance = folder / 'revised'
    folder_guidance.mkdir()
    (folder_guidance / '00-skill.blank.md').write_text(before + '\n\n' + prefix + '\n')
    (folder_guidance / '10-preview.blank.md').write_text(preview + '\n')
    (folder_guidance / '20-skill.md').write_text(after.lstrip('\n'))
    write_study(folder, 'revised', '10-preview.blank.md')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--cases', choices=('development', 'confirmation'))
    inputs.add_argument('--freeze-revision', type=Path, metavar='SKILL.md')
    parser.add_argument('--shell-ref', default=SHELL_REF)
    parser.add_argument('--historical', action='store_true', help='omit the shell from Pi’s context')
    args = parser.parse_args()
    if args.freeze_revision:
        freeze_revision(args.output, args.freeze_revision.read_text())
    else:
        prepare(args.output, args.cases, args.shell_ref, args.historical)
