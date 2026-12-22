"""Generate one-fragment-removal studies under tmp/zsh-ablation-studies.

Each study reuses tasks copied from native/ or stress/ and removes one zsh
fragment. Run each with `--conditions without`; compare with the matching
cases of the full-guidance run. Fragment 29 (comments) has no case: models
did not write comments in any condition, so it stays an untested safeguard.
"""
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'tmp/zsh-ablation-studies'
STUDIES = {
    'intro': ('25-zsh-shell.md', 'native', ['word-list', 'exit-code', 'ci-step']),
    'intro-stress': ('25-zsh-shell.md', 'stress', ['bash-override']),
    'expansion': ('26-zsh-expansion.md', 'native',
                  ['env-colon', 'curl-status', 'delete-logs', 'word-list', 'echo-bang']),
    'builtins': ('27-zsh-builtins.md', 'native', ['host-list', 'indirect-var', 'confirm-delete']),
    'names': ('28-zsh-reserved-names.md', 'native', ['exit-code']),
    'scope': ('30-zsh-scope.md', 'native', ['ci-step']),
}
TOML = '''schema_version = 1
guidance_dir = "../../../roles/common/files/pi/base-fragments"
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
    for case in cases:
        shutil.copytree(HERE / source / 'tasks' / case, OUT / name / 'tasks' / case)
    (OUT / name).mkdir(parents=True, exist_ok=True)
    (OUT / name / 'study.toml').write_text(TOML.format(fragment=fragment))
    print(name)
