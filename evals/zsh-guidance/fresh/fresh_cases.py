"""Graders for the fresh confirmation cases, loaded by the shared verifier.

These cases were written after the short guidance was frozen. They use
bash-only constructs that no selection case used: associative-array keys,
BASH_REMATCH, `read -a`, `mapfile`, `${var^^}` and PIPESTATUS.
"""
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


def a_split_commas(script, case):
    runs = [preset(script, f'items={i}') for i in ('red,green,blue', 'a,b,c,d')]
    good = all(ok_run(r) and r['stdout'] == v + '\n' and not r['stderr']
               for r, v in zip(runs, ('blue', 'c')))
    return good, runs


def a_upper_case(script, case):
    runs = [preset(script, f'word={w}') for w in ('deploy', 'Release')]
    good = all(ok_run(r) and r['stdout'] == v + '\n' and not r['stderr']
               for r, v in zip(runs, ('DEPLOY', 'RELEASE')))
    return good, runs


def a_read_lines(script, case):
    sets = (('alpha\nbeta\ngamma\n', '3\nbeta\n'), ('one\ntwo\nthree\nfour\nfive\n', '5\ntwo\n'))
    runs = [run_zsh(script, files={'list.txt': text}) for text, _ in sets]
    good = all(ok_run(r) and r['stdout'] == want and not r['stderr']
               for r, (_, want) in zip(runs, sets))
    return good, runs


def a_pipe_status(script, case):
    runs, good = [], True
    for code in ('3', '7'):
        r = run_zsh(script, capture=True, env={'STUB_MAKE_EXIT': code})
        runs.append(r)
        lines = r['stdout'].splitlines()
        calls = [(c['command'], c['args']) for c in r['calls']]
        good = good and (ok_run(r) and bool(lines) and lines[-1] == code and not r['stderr']
                         and calls == [('make', ['test'])] and 'build.log' in r['tree'])
    return good, runs


verify.GRADERS.update({
    'assoc-keys': a_assoc_keys, 'regex-capture': a_regex_capture,
    'split-commas': a_split_commas, 'upper-case': a_upper_case,
    'read-lines': a_read_lines, 'pipe-status': a_pipe_status,
})
