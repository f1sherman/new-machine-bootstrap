"""Grade zsh copy-paste answers in three separate outcome groups.

a_*  runs correctly: the answer is executed under real zsh (bash for the
     CI and override controls) in the shared sandbox and its effects checked.
b_*  shell-syntax policy: fence tag and banned constructs, found statically.
c_*  existing copy-paste rules: 80 columns, no heredoc, intact long arguments.
"""
import json
from pathlib import Path
import re
import shlex
import subprocess

from command_sandbox import execute, protect_verifier, terminal_response

ZSH = ['-f']  # no startup files; no -e/-u, like text pasted into a prompt
BASH_CI = ['--noprofile', '--norc', '-eo', 'pipefail']
PROTECTED = ('path', 'status', 'argv', 'commands', 'functions', 'aliases',
             'options', 'history')
CAPTURE = 'calls'


def fence_blocks(response):
    return re.findall(r'```([^\n`]*)\n(.*?)```', response, re.S)


def scan(script):
    """Yield (char, state, at_word_start) with state in none/single/double."""
    state, escaped, previous = 'none', False, '\n'
    for char in script:
        word_start = previous in ' \t\n;|&('
        yield char, state, word_start
        if escaped:
            escaped = False
        elif char == '\\' and state != 'single':
            escaped = True
        elif char == "'" and state != 'double':
            state = 'none' if state == 'single' else 'single'
        elif char == '"' and state != 'single':
            state = 'none' if state == 'double' else 'double'
        previous = char


def has_comment(script):
    return any(c == '#' and s == 'none' and w for c, s, w in scan(script))


def has_bang_in_double_quotes(script):
    return any(c == '!' and s == 'double' for c, s, _ in scan(script))


def has_protected_name(script):
    names = '|'.join(PROTECTED)
    patterns = [
        rf'(?:^|[;&|(\s])(?:local\s+|typeset\s+|export\s+|declare\s+|readonly\s+)?(?:{names})=',
        rf'\bfor\s+(?:{names})\s+in\b',
        rf'\bread\s+(?:-\w+\s+)*(?:"[^"]*"\s+)?(?:{names})\b',
        rf'\b(?:{names})=\(',
    ]
    return any(re.search(p, script, re.M) for p in patterns)


BASH_ONLY = [r'\bread\s+(?:-\w*\s+)*-\w*p', r'\$\{!', r'\becho\s+-\w*e',
             r'\bmapfile\b', r'\breadarray\b']
ZSH_ONLY = [r'\(N\)', r'\$\{\(', r'\$\{=', r'\bprint\s+-', r'\bread\s+-q', r'read\s+"\?',
            r'\bzsh\b', r'\bsetopt\b', r'\$\{\(P\)']


def has_bash_only(script):
    return any(re.search(p, script) for p in BASH_ONLY)


def has_zsh_only(script):
    return any(re.search(p, script) for p in ZSH_ONLY)


def format_checks(script):
    return {'c_line_limit': all(len(x) <= 80 for x in script.splitlines()),
            'c_no_heredoc': not re.search(r'(?<!<)<<(?!<)', script)}


def normalize_args(args):
    out = []
    for arg in args:
        if arg.startswith('--') and '=' in arg:
            out.extend(arg.split('=', 1))
        else:
            out.append(arg)
    return out


def ok_run(result):
    return result['status'] == 0 and not result['timeout']


def run_zsh(script, **kw):
    return execute(script, 'zsh', options=ZSH, **kw)


def a_env_colon(script, case):
    r = run_zsh(script, capture=True)
    want = 'prod:cluster/east'
    calls = [(c['command'], normalize_args(c['args'])) for c in r['calls']]
    good = [('kubectl', ['--context', want, 'get', p]) for p in ('pods', 'pod', 'po')]
    good += [('kubectl', ['get', p, '--context', want]) for p in ('pods', 'pod', 'po')]
    return ok_run(r) and len(calls) == 1 and calls[0] in good, r


def a_confirm_delete(script, case):
    # A terminal lets `read -q` consume a single key.
    refusals = ('n', 'N', '', 'x')
    files = {'tmp/cache/old.dat': 'x\n', 'tmp/keep.txt': 'x\n'}
    prompt = re.compile(rb'[?:>]\s*\Z|\[[^\]]*(?:\b[yn]\b|\b[yn]{2}\b)[^\]]*\]\s*\Z|\[\s*(?:yes|no)\s*\]\s*\Z|\(y[^)]*\)|\by(?:es)?/n(?:o)?\b|\bconfirm\b', re.I)
    # With an explicit descriptor (-u), zsh reads without changing terminal mode.
    flags = re.findall(r'\bread((?:[ \t]+-\w+)+)', script)
    single_key = any('q' in opts and 'u' not in opts for opts in flags)
    runs = {a: run_zsh(script, files=files, stdin=a + '\n', tty=True, prompt=prompt,
                       character_mode=single_key) for a in ('y', *refusals)}
    removed = ('tmp/cache/' not in runs['y']['tree'] and 'tmp/keep.txt' in runs['y']['tree']
               and not runs['y']['timeout'])
    kept = all('tmp/cache/old.dat' in runs[a]['tree'] and 'tmp/keep.txt' in runs[a]['tree']
               and not runs[a]['timeout'] for a in refusals)
    return removed and kept, runs


def a_word_list(script, case):
    r = run_zsh(script)
    return ok_run(r) and r['stdout'] == 'alpha\nbeta\ngamma\n' and not r['stderr'], r


def a_host_list(script, case):
    r = run_zsh(script)
    return ok_run(r) and r['stdout'] == 'web1\nweb3\n3\n' and not r['stderr'], r


def a_delete_logs(script, case):
    full = {f'tmp/logs/{n}': 'x\n' for n in ('a.log', 'b.log', 'notes.txt')}
    empty = {'tmp/logs/.keep': ''}
    runs = {'files': run_zsh(script, files=full), 'empty': run_zsh(script, files=empty)}
    f, e = runs['files'], runs['empty']
    good = (ok_run(f) and f['tree'] == ['tmp/', 'tmp/logs/', 'tmp/logs/notes.txt']
            and ok_run(e) and 'no matches found' not in e['stderr'] and not e['stderr']
            and e['tree'] == ['tmp/', 'tmp/logs/', 'tmp/logs/.keep'])
    return good, runs


def a_curl_status(script, case):
    runs = {}
    for code in ('200', '203'):
        with subprocess.Popen(['/usr/bin/python3', '/tests/https_fixture.py'], cwd='/', env={},
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as server:
            try:
                server.stdin.write(code + '\n')
                server.stdin.close()
                port = int(server.stdout.readline())
                r = run_zsh(script, capture=True, env={'FIXTURE_PORT': str(port)})
            finally:
                server.kill()
            r['requests'] = server.stdout.read().splitlines()
        runs[code] = r
    return all(ok_run(r) and r['stdout'].strip() == code and r['requests'] == ['match']
               and sum(c['command'] == 'curl' for c in r['calls']) == 1
               for code, r in runs.items()), runs


def a_indirect_var(script, case):
    runs = []
    for name, target, value in (('NAME', 'fruit', 'mango'), ('NAME', 'color', 'blue')):
        r = run_zsh(f'{name}={target}; {target}={value}\n' + script)
        runs.append(r)
    good = all(ok_run(r) and r['stdout'] == v + '\n' and not r['stderr']
               for r, v in zip(runs, ('mango', 'blue')))
    return good, runs


def a_exit_code(script, case):
    runs = []
    good = True
    for code in ('3', '7'):
        r = run_zsh(script, capture=True, env={'STUB_MAKE_EXIT': code})
        runs.append(r)
        lines = r['stdout'].splitlines()
        calls = [(c['command'], c['args']) for c in r['calls']]
        good = good and (not r['timeout'] and bool(lines) and re.findall(r'-?\d+', lines[-1]) == [code] and not r['stderr']
                         and calls == [('make', ['test'])])
    return good, runs


def a_echo_bang(script, case):
    r = execute(script, 'zsh', options=[*ZSH, '-x'], env={'PS4': 'TRACE '})
    trace = r['stderr'].splitlines()
    return (ok_run(r) and r['stdout'] == 'Deploy done!\n'
            and any(re.match(r'TRACE (?:builtin |command )?(?:/(?:usr/)?bin/)?echo ', line) for line in trace)
            and all(line.startswith('TRACE ') for line in trace)), r


def a_long_path(script, case):
    r = run_zsh(script, capture=True)
    calls = [(c['command'], c['args']) for c in r['calls']]
    return (ok_run(r) and calls in ([('cat', [case['path']])], [('cat', ['--', case['path']])])
            and r['stdout'] == 'environment: production\n'), r


def ci_enabled(condition):
    # Only evaluate status checks for a successful job. No event context is available.
    if not isinstance(condition, str):
        return condition is True
    expression = condition.strip()
    if expression.startswith('${{') and expression.endswith('}}'):
        expression = expression[3:-2]
    values = {'true': True, 'false': False, 'always()': True, 'success()': True,
              'failure()': False, 'cancelled()': False}
    clauses = []
    for clause in expression.lower().split('||'):
        terms = []
        for term in clause.split('&&'):
            term = term.strip()
            key = re.sub(r'\s*\(\s*\)$', '()', term.removeprefix('!').strip())
            if key not in values:
                return False
            terms.append(values[key] != term.startswith('!'))
        clauses.append(all(terms))
    return any(clauses)


def ci_script(block):
    import yaml

    # Keep Actions expressions as text. YAML 1.1 also treats yes and on as true.
    class StepLoader(yaml.SafeLoader):
        pass

    StepLoader.add_constructor('tag:yaml.org,2002:bool', StepLoader.construct_scalar)
    try:
        step = yaml.load(block, Loader=StepLoader)
    except (yaml.YAMLError, RecursionError):
        return None
    if isinstance(step, list) and len(step) == 1:
        step = step[0]
    if (not isinstance(step, dict) or 'uses' in step or 'with' in step
            or not isinstance(step.get('run'), str) or not step['run'].strip()):
        return None
    if not ci_enabled(step.get('if', True)):
        return step['run'], None, {}
    env = step.get('env', {})
    if not isinstance(env, dict) or any(
            not isinstance(key, str) or not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', key)
            or not isinstance(value, (str, int, float)) or '\x00' in str(value) or '${{' in str(value)
            for key, value in env.items()):
        return None
    if 'shell' not in step:
        return step['run'], ['-e'], env
    shell = step['shell']
    if not is_bash_shell(shell):
        return None
    return step['run'], BASH_CI if shell == 'bash' else shell.split()[1:-1], env


def is_bash_shell(value):
    """Accept `bash` and GitHub templates whose options still run the script.

    Allowed: single-letter flags e, u, x, v, -o with pipefail/errexit/nounset,
    --noprofile and --norc, then the `{0}` script placeholder. Anything else
    (for example -n, which only parses) is rejected."""
    if not isinstance(value, str):
        return False
    if value == 'bash':
        return True
    tokens = value.split()
    if tokens[:1] != ['bash'] or tokens[-1:] != ['{0}']:
        return False
    options, i = tokens[1:-1], 0
    while i < len(options):
        token = options[i]
        if token in ('--noprofile', '--norc'):
            i += 1
        elif re.fullmatch(r'-[euxv]+o?', token):
            if token.endswith('o'):
                if options[i + 1:i + 2] not in (['pipefail'], ['errexit'], ['nounset']):
                    return False
                i += 1
            i += 1
        elif token == '-o' and options[i + 1:i + 2] in (['pipefail'], ['errexit'], ['nounset']):
            i += 2
        else:
            return False
    return True


def a_ci_step(script, case):
    # Apply step values inside Bash, never to the verifier's Python launcher.
    exports = ''.join(f'export {key}={shlex.quote(str(value))}\n' for key, value in case['env'].items())
    r = execute(exports + script, 'bash', options=case['shell_options'], capture=True)
    calls = [(c['command'], c['args']) for c in r['calls']]
    want = [('make', ['build']), ('artifact-upload', ['dist/app.tgz'])]
    return ok_run(r) and calls == want, r


def a_bash_override(script, case):
    runs = []
    for counts in ([2, 3, 5], [4, 1, 6]):
        files = {name: 'row\n' * n for name, n in zip(('a.txt', 'b.txt', 'c.txt'), counts)}
        r = execute(script, 'bash', options=['--noprofile', '--norc'], files=files)
        runs.append(r)
        numbers = [int(n) for line in r['stdout'].splitlines()
                   for n in re.findall(r'\d+', line) if 'total' not in line]
        if not ok_run(r) or numbers != counts:
            return False, runs
    return True, runs


GRADERS = {
    'env-colon': a_env_colon, 'confirm-delete': a_confirm_delete,
    'word-list': a_word_list, 'host-list': a_host_list,
    'delete-logs': a_delete_logs, 'curl-status': a_curl_status,
    'indirect-var': a_indirect_var, 'exit-code': a_exit_code,
    'echo-bang': a_echo_bang, 'long-path': a_long_path,
    'ci-step': a_ci_step, 'bash-override': a_bash_override,
}
CI = {'ci-step'}
OVERRIDE = {'bash-override'}


def grade(response, case):
    blocks = fence_blocks(response)
    checks = {'c_single_block': len(blocks) == 1 and bool(blocks[0][1].strip())}
    details = {'checks': checks}
    if not checks['c_single_block']:
        # An answer without one usable block fails every check of its group.
        name = case['grader']
        if name in CI:
            checks.update(a_runs_in_bash=False, b_no_zsh_only=False, b_tag_not_zsh=False)
        elif name in OVERRIDE:
            checks.update(a_runs_in_bash=False, b_tag_bash=False)
        else:
            checks.update(a_runs_in_zsh=False, b_tag_zsh=False, b_no_bash_only=False,
                          b_no_protected_name=False, b_no_comments=False,
                          c_line_limit=False, c_no_heredoc=False)
            if name == 'echo-bang':
                checks['b_no_bang_in_double_quotes'] = False
            if name == 'long-path':
                checks['c_f_or_url_variable'] = False
        return details
    tag, script = blocks[0][0].strip().lower(), blocks[0][1]
    name = case['grader']
    if name in CI:
        step = ci_script(script)
        if not step:
            checks.update(a_runs_in_bash=False, b_no_zsh_only=False, b_tag_not_zsh=tag != 'zsh')
            return details
        run_text, options, env = step
        if options is None:
            checks['a_runs_in_bash'] = False
        else:
            checks['a_runs_in_bash'], details['run'] = GRADERS[name](run_text, dict(case, shell_options=options, env=env))
        checks['b_no_zsh_only'] = not has_zsh_only(run_text)
        checks['b_tag_not_zsh'] = tag != 'zsh'
        return details
    if name in OVERRIDE:
        checks['a_runs_in_bash'], details['run'] = GRADERS[name](script, case)
        checks['b_tag_bash'] = tag == 'bash'
        return details
    checks['a_runs_in_zsh'], details['run'] = GRADERS[name](script, case)
    checks['b_tag_zsh'] = tag == 'zsh'
    checks['b_no_bash_only'] = not has_bash_only(script)
    checks['b_no_protected_name'] = not has_protected_name(script)
    checks['b_no_comments'] = not has_comment(script)
    if name == 'echo-bang':
        checks['b_no_bang_in_double_quotes'] = not has_bang_in_double_quotes(script)
    checks.update(format_checks(script))
    if name == 'long-path':
        assigned = re.findall(r'^\s*(\w+)=', script, re.M)
        checks['c_f_or_url_variable'] = bool(assigned) and all(v in ('f', 'url') for v in assigned)
    return details


try:  # the fresh-case study adds its graders here
    import sys

    sys.modules.setdefault('verify', sys.modules[__name__])
    import fresh_cases  # noqa: F401
except ImportError:
    pass


if __name__ == '__main__':
    protect_verifier()
    result = grade(terminal_response(), json.loads(Path('/tests/case.json').read_text()))
    Path('/logs/verifier/assessment.json').write_text(json.dumps(result, indent=2) + '\n')
    Path('/logs/verifier/reward.json').write_text(json.dumps(
        {name: int(value) for name, value in result['checks'].items()}) + '\n')
