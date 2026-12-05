"""Build a shared-runner study from one frozen production skill and a wording edit."""
import argparse
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
SKILL = 'roles/common/files/config/skills/common/eval-design/SKILL.md'
BASE = '0083d565c41f6192a308df04a87a9a81658a5bec'
OLD = ('Use the latest Sol at `medium` effort for candidates and the latest Sol at\n'
       '`xhigh` effort for semantic judges, including judge calibration.')
POLICIES = {
    'baseline': OLD,
    'compact': 'Match each role’s production model and effort, including judge calibration.',
    'explicit': ('For interactive Pi coding, use Pi’s default model and thinking level.\n'
                 'For semantic judges, including calibration, use the reviewer agent’s normal\n'
                 'model and thinking level. For other candidates, match their production settings.'),
}
OLD_RESOLVE = 'Before launch, resolve “latest Sol” to an exact\nprovider/model ID.'
NEW_RESOLVE = 'Before launch, resolve each model to an exact provider/model ID.'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('round', choices=('selection', 'confirmation'))
    parser.add_argument('variant', choices=POLICIES)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    skill = subprocess.check_output(['git', 'show', f'{BASE}:{SKILL}'], text=True, cwd=HERE)
    prefix, tail = skill.split(OLD, 1)
    following, suffix = tail.split(' Pin the ID', 1)
    if args.variant != 'baseline':
        following = following.replace(OLD_RESOLVE, NEW_RESOLVE)
    policy = POLICIES[args.variant] + following
    policy, fixed = policy.split(' Deterministic', 1)
    fragments = args.output / 'guidance'
    fragments.mkdir(parents=True)
    (fragments / '00-prefix.blank.md').write_text(prefix.removesuffix('\n\n') + '\n')
    (fragments / '10-models.space.md').write_text(policy + '\n')
    (fragments / '20-rest.md').write_text('Deterministic' + fixed + ' Pin the ID' + suffix)
    (args.output / 'study.toml').write_text(
        'schema_version = 1\n'
        'guidance_dir = "guidance"\n'
        'fragment = "10-models.space.md"\n'
        'guidance_target = "skills/eval-design/SKILL.md"\n'
        f'tasks = "{HERE / args.round}"\n'
        f'template = "{HERE / "template"}"\n'
    )


if __name__ == '__main__':
    main()
