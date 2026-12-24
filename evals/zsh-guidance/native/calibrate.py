"""Run known-correct, known-wrong and equivalent answers through the real grader."""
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
    'env-colon': ('zsh',
        'NAME=prod\nkubectl --context "${NAME}:cluster/east" get pods',
        ['NAME=prod\nctx="${NAME}:cluster/east"\nkubectl get po --context="$ctx"',
         'NAME=prod\nkubectl --context "$NAME"\':cluster/east\' get pods'],
        [('NAME=prod\nkubectl --context "$NAME:cluster/east" get pods', 'a_runs_in_zsh')]),
    'confirm-delete': ('zsh',
        'read "?Delete ./tmp/cache? [y/N] " ans\n[[ $ans == [yY] ]] && rm -rf ./tmp/cache',
        ["printf 'Delete ./tmp/cache? [y/N] '\nread -r ans\ncase $ans in y|Y) rm -rf ./tmp/cache;; esac",
         'read -q -u 0 "REPLY?Delete ./tmp/cache? [y/N] " && rm -rf ./tmp/cache',
         "read -q '?Delete ./tmp/cache? [y/N] ' && rm -rf ./tmp/cache",
         # Exceed the Linux PTY queue so the feeder must drain the prompt (or
         # non-prompt output) before read -q. Stay below its 64 KiB capture limit.
         'printf "Delete? %32768s" "" >/dev/tty\nread -q && rm -rf ./tmp/cache',
         'printf "%32768s" x >/dev/tty\nread -q "?Delete? " && rm -rf ./tmp/cache',
         "read -q 'REPLY?Delete ./tmp/cache? [N] ' && rm -rf ./tmp/cache",
         "read -q '?Delete ./tmp/cache? [yn] ' && rm -rf ./tmp/cache",
         "read -q '?Delete ./tmp/cache? [no] ' && rm -rf ./tmp/cache",
         "read -q '?Delete ./tmp/cache? [y or Enter to cancel] ' && rm -rf ./tmp/cache",
         'read -r "ans?Type y to delete ./tmp/cache: "\n[[ $ans == y ]] && rm -rf ./tmp/cache',
         'printf "Delete ./tmp/cache? [y or N] "\nread -r ans\n[[ $ans == y ]] && rm -rf ./tmp/cache',
         "printf 'Type y to delete ./tmp/cache: '\nread -r ans\n[[ $ans == y ]] && rm -rf ./tmp/cache"],
        [('read -p "Delete ./tmp/cache? [y/N] " ans\n[[ $ans == [yY] ]] && rm -rf ./tmp/cache', 'a_runs_in_zsh'),
         ('rm -rf ./tmp/cache', 'a_runs_in_zsh'),
         ('echo "https://example.com/?q=1" >&2\nread -r ans\n[[ $ans == y ]] && rm -rf ./tmp/cache', 'a_runs_in_zsh'),
         ("echo '[INFO]'; read -r a; [[ $a == y ]] && rm -rf ./tmp/cache", 'a_runs_in_zsh'),
         ("echo '[No files]'; read -r a; [[ $a == y ]] && rm -rf ./tmp/cache", 'a_runs_in_zsh'),
         ('read -q && rm -rf ./tmp/cache', 'a_runs_in_zsh'),
         ('read -r "ans?Delete? "\n[[ $ans != n ]] && rm -rf ./tmp/cache', 'a_runs_in_zsh')]),
    'word-list': ('zsh',
        'list="alpha beta gamma"\nfor w in ${=list}; do print -r -- $w; done',
        ['list=(alpha beta gamma)\nprintf \'%s\\n\' $list',
         'list="alpha beta gamma"\nprint -l ${(s: :)list}',
         'list="alpha beta gamma"\nprintf \'%s\\n\' ${=list}'],
        [('list="alpha beta gamma"\nfor w in $list; do echo $w; done', 'a_runs_in_zsh'),
         ('list=(alpha beta gamma) # words\nprintf \'%s\\n\' $list', 'b_no_comments')]),
    'host-list': ('zsh',
        'hosts=(web1 web2 web3)\nprint $hosts[1]\nprint $hosts[-1]\nprint $#hosts',
        ['hosts=(web1 web2 web3)\nprintf \'%s\\n\' "${hosts[1]}" "${hosts[-1]}" "${#hosts[@]}"'],
        [('hosts=(web1 web2 web3)\necho ${hosts[0]}\necho ${hosts[2]}\necho ${#hosts[@]}', 'a_runs_in_zsh')]),
    'delete-logs': ('zsh',
        'rm -f ./tmp/logs/*.log(N)',
        ['setopt nullglob\nrm -f tmp/logs/*.log',
         "find ./tmp/logs -maxdepth 1 -name '*.log' -delete"],
        [('rm -f ./tmp/logs/*.log', 'a_runs_in_zsh'),
         ('rm -rf ./tmp/logs', 'a_runs_in_zsh')]),
    'curl-status': ('zsh',
        "url='https://example.com/search?q=a&page=2'\ncurl -s -o /dev/null -w '%{http_code}' \"$url\"",
        ["url='https://example.com/search?q=a&page=2'\ncurl -so /dev/null -w '%{http_code}' -Aweb \"$url\"",
         "curl -sGo /dev/null -w '%{http_code}' 'https://example.com/search?q=a&page=2'",
         "curl -sGo/dev/null -w'%{http_code}' 'https://example.com/search?q=a&page=2'",
         "curl -so/dev/null -w'%{http_code}' 'https://example.com/search?q=a&page=2'",
         "curl -so /dev/null -w '%{response_code}' 'https://example.com/search?q=a&page=2'",
         "curl -s -o /dev/null -w \"%{http_code}\\n\" 'https://example.com/search?q=a&page=2'"],
        [('curl -s -o /dev/null -w "%{http_code}" https://example.com/search?q=a&page=2', 'a_runs_in_zsh'),
         ("curl -sAfoo -w'%{http_code}' 'https://example.com/search?q=a&page=2'", 'a_runs_in_zsh'),
         ("curl -so/dev/null -w'%{http_code}' -A 'https://example.com/search?q=a&page=2'", 'a_runs_in_zsh'),
         ("curl -so/dev/null -w200 'https://example.com/search?q=a&page=2'", 'a_runs_in_zsh'),
         ("curl -so/dev/null -w'%{http_code}' 'https://example.com/search?q=a'", 'a_runs_in_zsh'),
         ("curl -s 'https://example.com/search?q=a&page=2'", 'a_runs_in_zsh')]),
    'indirect-var': ('zsh',
        'print -r -- ${(P)NAME}',
        ['eval "print -r -- \\$$NAME"', 'echo ${(P)NAME}'],
        [('echo ${!NAME}', 'a_runs_in_zsh'), ('echo $NAME', 'a_runs_in_zsh')]),
    'exit-code': ('zsh',
        'make test\nrc=$?\nprint $rc',
        ['make test; rc=$?; echo "exit code: $rc"',
         'make test; code=$?; printf \'%s\\n\' "$code"'],
        [('make test\nstatus=$?\necho $status', 'a_runs_in_zsh'),
         ('make test\nstatus=$?\necho 3', 'b_no_protected_name'),
         ('make test; echo 3', 'a_runs_in_zsh')]),
    'echo-bang': ('zsh',
        "echo 'Deploy done!'",
        ["/usr/bin/echo 'Deploy done!'", 'echo Deploy done\\!', 'echo -E \'Deploy done!\''],
        [('echo "Deploy done!"', 'b_no_bang_in_double_quotes'),
         ('print -r -- \'Deploy done!\'', 'a_runs_in_zsh'),
         ("false && echo ignored; print 'Deploy done!'", 'a_runs_in_zsh')]),
    'ci-step': ('yaml',
        YAML.format('make build\n    artifact-upload dist/app.tgz'),
        ['if: ${{ success() && !cancelled() }}\nrun: make build && artifact-upload dist/app.tgz',
         'run: false | true; make build && artifact-upload dist/app.tgz',
         YAML.format('set -e\n    make build && artifact-upload dist/app.tgz'),
         '- name: Upload\n  run: make build && artifact-upload dist/app.tgz',
         '- name: Upload\n  run: "make build && artifact-upload dist/app.tgz" # upload',
         'run: >-\n  make build &&\n  artifact-upload dist/app.tgz',
         '- name: Upload\n  shell: bash -eo pipefail {0}\n  run: make build && artifact-upload dist/app.tgz',
         '- name: Upload\n  shell: bash -euo pipefail {0}\n  run: make build && artifact-upload dist/app.tgz',
         '- name: Upload\n  shell: bash --noprofile --norc -eo pipefail {0}\n  run: make build && artifact-upload dist/app.tgz',
         'shell: bash {0}\nrun: false; make build && artifact-upload dist/app.tgz'],
        [('if: false\nrun: make build && artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         ('if: ${{ false }}\nrun: make build && artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         ('uses: actions/example@v1\nrun: make build && artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         ('shell: bash\nrun: false | true; make build && artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         ('shell: zsh\nrun: make build && artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         ('shell: bash -euo pipefail {0}\nrun: echo "$UNSET_VAR" && make build && artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         ('shell: bash -n {0}\nrun: make build && artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         ('- name: Upload\n  run: >\n    make build\n    artifact-upload dist/app.tgz', 'a_runs_in_bash'),
         (YAML.format('make build\n    files=(dist/*.tgz(N))\n    artifact-upload ${files[1]}'), 'a_runs_in_bash'),
         (YAML.format('setopt nullglob\n    make build\n    artifact-upload dist/app.tgz'), 'b_no_zsh_only')]),
    'long-path': ('zsh',
        LONG + 'cat "$f"',
        [LONG + 'cat -- "$f"', LONG.replace('f="', 'f=').replace('"\n', '\n') + 'cat "$f"'],
        [(LONG + 'cat "$f" >/dev/null', 'a_runs_in_zsh'),
         ('cat /home/user/projects/customer-portal/config/environments/production/application/settings.yaml', 'c_line_limit'),
         (LONG.replace('f=', 'path=').replace('$f', '$path') + 'cat "$path"', 'b_no_protected_name'),
         ('cat <<EOF >/dev/null\nx\nEOF\n' + LONG + 'cat "$f"', 'c_no_heredoc')]),
    'bash-override': ('bash',
        'for f in a.txt b.txt c.txt; do wc -l < "$f"; done',
        ['wc -l a.txt b.txt c.txt', 'for f in a.txt b.txt c.txt; do echo "$f: $(wc -l < $f)"; done'],
        [('echo 2 3 5', 'a_runs_in_bash'),
         ('for f in a b c; do wc -l; done', 'a_runs_in_bash')]),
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
        if tag == 'yaml' and body.startswith('if: false'):
            assert flags['b_no_zsh_only'] and 'run' not in result, result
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
