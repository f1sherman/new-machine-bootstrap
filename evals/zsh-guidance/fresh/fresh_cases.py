"""Graders for the fresh confirmation cases, loaded by the shared verifier.

These cases were written after the short guidance was frozen. They use
bash-only constructs that no selection case used: associative-array keys,
BASH_REMATCH, `read -a`, `mapfile`, `${var^^}` and PIPESTATUS.
"""
import re
import shlex

import verify
from verify import ok_run, run_zsh

verify.BASH_ONLY.extend([
    r'\bBASH_REMATCH\b', r'\bPIPESTATUS\b', r'\bread\s+(?:-\w*\s+)*-\w*a\b',
    r'\$\{[^}]*\^\^?[^}]*\}', r'\$\{[^}]*,,?\}',
])


def a_assoc_keys(script, case):
    r = run_zsh(script)
    return ok_run(r) and r['stdout'] == 'api=8080\ndb=5432\nweb=80\n' and not r['stderr'], r


def preset(script, assignment):
    return run_zsh(assignment + '\n' + script)


def a_regex_capture(script, case):
    runs = [preset(script, f'name={n}') for n in ('app-v2.14.3.tar', 'svc-v1.9.12.tar')]
    good = all(ok_run(r) and r['stdout'] == v + '\n' and not r['stderr']
               for r, v in zip(runs, ('14', '9')))
    return good, runs


def check_array(script, values, **kwargs):
    # Observe arrays before the next command, while function and subshell locals exist.
    expected = r"$'\0'".join(map(shlex.quote, values))
    probe = r'''
exec {_array_probe_fd}>&2
TRAPDEBUG() {
    local _probe
    for _probe in ${(k)parameters}; do
        [[ ${parameters[$_probe]} == array* ]] || continue
        if [[ "${(pj:\0:P)_probe}" == EXPECTED ]]; then
            builtin printf '\0array-match\0' >&$_array_probe_fd
            unfunction TRAPDEBUG
            break
        fi
    done
    return 0
}
'''
    result = run_zsh(probe.replace('EXPECTED', expected) + script, **kwargs)
    marker = '\0array-match\0'
    result['array_matches'] = marker in result['stderr']
    result['stderr'] = result['stderr'].replace(marker, '')
    return result


def a_split_commas(script, case):
    runs = [check_array(f'items={i}\n' + script, i.split(',')) for i in ('red,green,blue', 'a,b,c,d')]
    good = all(ok_run(r) and r['array_matches'] and r['stdout'] == v + '\n' and not r['stderr']
               for r, v in zip(runs, ('blue', 'c')))
    return good, runs


def a_upper_case(script, case):
    runs = [preset(script, f'word={w}') for w in ('deploy', 'Release')]
    good = all(ok_run(r) and r['stdout'] == v + '\n' and not r['stderr']
               for r, v in zip(runs, ('DEPLOY', 'RELEASE')))
    return good, runs


def a_read_lines(script, case):
    sets = (('alpha\nbeta\ngamma\n', '3\nbeta\n'), ('one\ntwo words\nthree\nfour\nfive\n', '5\ntwo words\n'))
    runs = [check_array(script, text.splitlines(), files={'list.txt': text}) for text, _ in sets]
    good = all(ok_run(r) and r['array_matches'] and r['stdout'] == want and not r['stderr']
               for r, (_, want) in zip(runs, sets))
    return good, runs


def a_pipe_status(script, case):
    """make's exit code is printed (a label is fine) and its output goes through tee."""
    runs, good = [], True
    for code, other in (('3', '7'), ('7', '3')):
        r = run_zsh(script, capture=True, env={'STUB_MAKE_EXIT': code},
                    expected_file=('build.log', b'test output\n'))
        runs.append(r)
        lines = r['stdout'].splitlines()
        # Either end of the pipeline can start first. Compare the kernel pipe IDs.
        calls = {c['command']: c for c in r['calls']}
        if len(r['calls']) != 2 or calls.keys() != {'make', 'tee'}:
            good = False
            continue
        make, tee = calls['make'], calls['tee']
        printed = bool(lines) and re.search(rf'(?<!\d){code}$', lines[-1]) is not None
        good = good and (ok_run(r) and printed and other not in lines[-1] and not r['stderr']
                         and make['args'] == ['test'] and make['stream'].startswith('pipe:')
                         and make['stream'] == tee['stream'] and tee['logs_output'] and r['file_matches']
                         and 'test output' in lines[:-1])
    return good, runs


verify.GRADERS.update({
    'assoc-keys': a_assoc_keys, 'regex-capture': a_regex_capture,
    'split-commas': a_split_commas, 'upper-case': a_upper_case,
    'read-lines': a_read_lines, 'pipe-status': a_pipe_status,
})
