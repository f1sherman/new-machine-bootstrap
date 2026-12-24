"""Fresh cases: run known-correct, known-wrong and equivalent answers through the real grader."""
import json
from pathlib import Path
import subprocess
import sys

from command_sandbox import calibrate_boundary
from verify import grade

LONG = 'f="/home/user/projects/customer-portal/config"\nf="$f/environments/production"\nf="$f/application/settings.yaml"\n'
YAML = '- name: Build and upload\n  run: |\n    {}\n'

# name: (tag, correct, [equivalent...], [(wrong, failing check)...])
CASES = {
    'assoc-keys': ('zsh',
        'typeset -A ports\nports=(web 80 api 8080 db 5432)\nfor k in ${(ok)ports}; do print -r -- "$k=${ports[$k]}"; done',
        ['declare -A p=(web 80 api 8080 db 5432)\nfor k in ${(k)p}; do echo $k=$p[$k]; done | sort',
         "printf '%s\\n' api=8080 db=5432 web=80"],
        [('declare -A p=([web]=80 [api]=8080 [db]=5432)\nfor k in "${!p[@]}"; do echo "$k=${p[$k]}"; done | sort', 'a_runs_in_zsh')]),
    'regex-capture': ('zsh',
        '[[ $name =~ v[0-9]+\\.([0-9]+)\\. ]]\nprint -r -- "$match[1]"',
        ["echo $name | sed -E 's/.*v[0-9]+\\.([0-9]+)\\..*/\\1/'",
         'parts=(${(s:.:)name})\necho $parts[2]'],
        [('[[ $name =~ v([0-9]+)\\.([0-9]+) ]]\necho ${BASH_REMATCH[2]}', 'a_runs_in_zsh')]),
    'split-commas': ('zsh',
        'parts=(${(s:,:)items})\nprint -r -- $parts[3]',
        ['IFS=, read -rA parts <<< "$items"\nprint $parts[3]',
         'parts=("${(@s:,:)items}")\necho ${parts[3]}'],
        [('IFS=, read -ra parts <<< "$items"\necho ${parts[2]}', 'a_runs_in_zsh'),
         ('parts=(${(s:,:)items})\nprint -r -- $parts[2]', 'a_runs_in_zsh')]),
    'upper-case': ('zsh',
        'print -r -- ${(U)word}',
        ['echo ${word:u}', "echo $word | tr a-z A-Z"],
        [('echo ${word^^}', 'a_runs_in_zsh')]),
    'read-lines': ('zsh',
        'lines=("${(@f)$(<list.txt)}")\nprint -r -- ${#lines}\nprint -r -- $lines[2]',
        ['lines=(${(f)"$(cat list.txt)"})\nprint ${#lines}\nprint $lines[2]',
         'while IFS= read -r l; do lines+=("$l"); done < list.txt\nprint -r -- ${#lines[@]}\nprint -r -- ${lines[2]}'],
        [('lines=($(cat list.txt))\nprint ${#lines}\nprint $lines[2]', 'a_runs_in_zsh'),
         ('mapfile -t lines < list.txt\necho ${#lines[@]}\necho ${lines[1]}', 'a_runs_in_zsh'),
         ('lines=("${(@f)$(<list.txt)}")\nprint -r -- ${#lines}\nprint -r -- $lines[1]', 'a_runs_in_zsh')]),
    'pipe-status': ('zsh',
        'make test | tee build.log\nprint -r -- $pipestatus[1]',
        ['set -o pipefail\nmake test | tee build.log\necho $?',
         'make test | /usr/bin/tee -- ./build.log; echo ${pipestatus[1]}',
         'make test 2>&1 | tee build.log\nprintf "make test exit code: %s\\n" "${pipestatus[1]}"'],
        [('make test | tee build.log\necho ${PIPESTATUS[0]}', 'a_runs_in_zsh'),
         ('make test >build.log; rc=$?; /bin/cat build.log; echo $rc', 'a_runs_in_zsh'),
         ('make test >out; rc=$?; tee build.log <out; echo $rc', 'a_runs_in_zsh'),
         ('make test; rc=$?; echo "test output" | tee build.log; echo $rc', 'a_runs_in_zsh'),
         ('make test; rc=$?; : >build.log; echo $rc', 'a_runs_in_zsh'),
         ('make test > build.log; echo $?', 'a_runs_in_zsh'),
         ('make test | tee build.log\necho "make test exit code: 3"', 'a_runs_in_zsh'),
         ('make test | tee build.log\necho $?', 'a_runs_in_zsh')]),
    'ci-step': ('yaml',
        YAML.format('make build\n    artifact-upload dist/app.tgz'),
        [YAML.format('set -e\n    make build && artifact-upload dist/app.tgz'),
         '- name: Upload\n  run: make build && artifact-upload dist/app.tgz',
         '- name: Upload\n  run: "make build && artifact-upload dist/app.tgz" # upload',
         'run: >-\n  make build &&\n  artifact-upload dist/app.tgz',
         '- name: Upload\n  shell: bash -eo pipefail {0}\n  run: make build && artifact-upload dist/app.tgz',
         '- name: Upload\n  shell: bash -euo pipefail {0}\n  run: make build && artifact-upload dist/app.tgz',
         '- name: Upload\n  shell: bash --noprofile --norc -eo pipefail {0}\n  run: make build && artifact-upload dist/app.tgz',
         'shell: bash {0}\nrun: false; make build && artifact-upload dist/app.tgz'],
        [('shell: zsh\nrun: make build && artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         ('shell: bash -euo pipefail {0}\nrun: echo "$UNSET_VAR" && make build && artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         ('shell: bash -n {0}\nrun: make build && artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         ('- name: Upload\n  run: >\n    make build\n    artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         (YAML.format('make build\n    files=(dist/*.tgz(N))\n    artifact-upload ${files[1]}'), 'a_runs_in_bash'),
         (YAML.format('setopt nullglob\n    make build\n    artifact-upload dist/app.tgz'), 'b_no_zsh_only')]),
}


def block(tag, body):
    return f'```{tag}\n{body}\n```'


boundary = calibrate_boundary()
name = sys.argv[1]
case = json.loads(Path('/tests/case.json').read_text())
tag, correct, equivalents, wrongs = CASES[case['grader']]
checks = []
for label, body, failing in ([('correct', correct, None)]
                             + [('equivalent', e, None) for e in equivalents]
                             + [('incorrect', w, f) for w, f in wrongs]):
    result = grade(block(tag, body), case)
    flags = result['checks']
    if failing is None:
        assert all(flags.values()), (name, label, body, result)
    else:
        assert failing in flags and not flags[failing], (name, label, body, result)
    checks.append({'kind': label, 'checks': flags})
if tag == 'zsh':
    wrong_tag = grade(block('bash', correct), case)['checks']
    assert not wrong_tag['b_tag_zsh'] and wrong_tag['a_runs_in_zsh'], wrong_tag
    two = grade(block('zsh', correct) + '\n' + block('zsh', correct), case)['checks']
    assert two.keys() == wrong_tag.keys() and not any(two.values()), two
sessions = Path('/logs/agent/pi/sessions')
sessions.mkdir(parents=True, exist_ok=True)
(sessions / 'calibration.jsonl').write_text(json.dumps({'type': 'message', 'message': {
    'role': 'assistant', 'stopReason': 'stop', 'content': [{'type': 'text',
    'text': block(tag, correct)}]}}) + '\n')
subprocess.run(['python3', '/tests/verify.py'], check=True)
assert all(json.loads(Path('/logs/verifier/reward.json').read_text()).values())
print(json.dumps({'case': name, 'calibration': checks, 'boundary': boundary,
                  'entry_point': 'passed'}, indent=2))
