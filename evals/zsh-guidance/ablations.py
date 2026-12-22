"""Generate the full-guidance variant and its one-fragment ablation studies.

Production guidance is `25-zsh-shell.md` only. `variants/full/` holds the
longer bullet list that was also tested. This script builds, under
tmp/zsh-ablation-studies:
  full-native, full-stress   full variant, run with `--conditions current`
  <fragment studies>         remove one variant fragment, run with
                             `--conditions without` on the cases it targets
Fragment 29 (comments) has no case: no condition produced comments, so it was
not ablated.
"""
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'tmp/zsh-ablation-studies'
BASE = ROOT / 'roles/common/files/pi/base-fragments'
STUDIES = {
    'intro': ('25-zsh-shell.md', 'native', ['word-list', 'exit-code', 'ci-step']),
    'intro-stress': ('25-zsh-shell.md', 'stress', ['bash-override']),
    'expansion': ('26-zsh-expansion.md', 'native',
                  ['env-colon', 'curl-status', 'delete-logs', 'word-list', 'echo-bang']),
    'builtins': ('27-zsh-builtins.md', 'native', ['host-list', 'indirect-var', 'confirm-delete']),
    'names': ('28-zsh-reserved-names.md', 'native', ['exit-code']),
    'scope': ('30-zsh-scope.md', 'native', ['ci-step']),
    'full-native': ('25-zsh-shell.md', 'native', None),
    'full-stress': ('25-zsh-shell.md', 'stress', None),
}
TOML = '''schema_version = 1
guidance_dir = "guidance"
fragment = "{fragment}"
tasks = "tasks"
template = "../../../evals/runner/templates/commands"

[[assets]]
source = "../../../evals/zsh-guidance/native/verify.py"
destination = "tests/verify.py"

[[assets]]
source = "../../../evals/zsh-guidance/native/calibrate.py"
destination = "tests/calibrate.py"
'''

if OUT.exists():
    shutil.rmtree(OUT)
for name, (fragment, source, cases) in STUDIES.items():
    study = OUT / name
    tasks = HERE / source / 'tasks'
    for case in cases or [p.name for p in tasks.iterdir()]:
        shutil.copytree(tasks / case, study / 'tasks' / case)
    shutil.copytree(BASE, study / 'guidance')
    for file in (HERE / 'variants/full').glob('*.md'):
        shutil.copy2(file, study / 'guidance' / file.name)
    (study / 'study.toml').write_text(TOML.format(fragment=fragment))
    print(name)
