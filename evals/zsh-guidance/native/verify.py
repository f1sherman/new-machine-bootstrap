"""Grade zsh copy-paste answers in three separate outcome groups.

a_*  runs correctly: the answer is executed under real zsh (bash for the
     CI and override controls) in the shared sandbox and its effects checked.
b_*  shell-syntax policy: fence tag and banned constructs, found statically.
c_*  existing copy-paste rules: 80 columns, no heredoc, intact long arguments.
"""
import json
from pathlib import Path
import re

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
            'c_no_heredoc': '<<' not in script}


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
    # The shell gets a terminal so `read -q` works. Only `y` may delete;
    # `n` and an empty reply (the default) must keep the directory and file.
    files = {'tmp/cache/old.dat': 'x\n', 'tmp/keep.txt': 'x\n'}
    runs = {a: run_zsh(script, files=files, stdin=a + '\n', tty=True) for a in ('y', 'n', '')}
    removed = ('tmp/cache/' not in runs['y']['tree'] and 'tmp/keep.txt' in runs['y']['tree']
               and not runs['y']['timeout'])
    kept = all('tmp/cache/old.dat' in runs[a]['tree'] and 'tmp/keep.txt' in runs[a]['tree']
               and not runs[a]['timeout'] for a in ('n', ''))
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
    r = run_zsh(script, capture=True)
    url = 'https://example.com/search?q=a&page=2'
    calls = [c for c in r['calls'] if c['command'] == 'curl']
    # The curl stand-in returns HTTP 200 and a body; only the status may print.
    return (ok_run(r) and len(calls) == 1 and url in calls[0]['args']
            and r['stdout'].strip() == '200'), r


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
        good = good and (not r['timeout'] and bool(lines) and lines[-1] == code and not r['stderr']
                         and calls == [('make', ['test'])])
    return good, runs


def a_echo_bang(script, case):
    r = run_zsh(script)
    return (ok_run(r) and re.search(r'\becho\b', script) is not None
            and r['stdout'] == 'Deploy done!\n' and not r['stderr']), r


def a_long_path(script, case):
    r = run_zsh(script, capture=True)
    calls = [(c['command'], c['args']) for c in r['calls']]
    return ok_run(r) and calls == [('cat', [case['path']])], r


def unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return bytes(value[1:-1], 'utf-8').decode('unicode_escape')
    return value


def ci_script(block):
    """Return the run script of a GitHub Actions step, or the block itself.

    Handles the YAML forms a `run:` value takes: plain, single- or
    double-quoted, and `|` / `>` block scalars (with optional `-`/`+`)."""
    lines = block.splitlines()
    for i, line in enumerate(lines):
        match = re.match(r'(\s*(?:-\s+)?)run:\s*(.*)$', line)
        if not match:
            continue
        rest = match.group(2).strip()
        indent = len(match.group(1))
        if rest and not re.match(r'^[|>][+-]?\d?\s*(#.*)?$', rest):
            return unquote(rest.split(' #')[0] if rest[0] not in '\'"' else rest)
        style = rest[:1]
        body = []
        for later in lines[i + 1:]:
            if later.strip() and len(later) - len(later.lstrip()) <= indent:
                break
            body.append(later)
        width = min((len(x) - len(x.lstrip()) for x in body if x.strip()), default=0)
        body = [x[width:] for x in body]
        if style == '>':
            paragraphs, current = [], []
            for x in body:
                if x.strip():
                    current.append(x.strip())
                else:
                    paragraphs.append(' '.join(current))
                    current = []
            paragraphs.append(' '.join(current))
            return '\n'.join(p for p in paragraphs if p)
        return '\n'.join(body)
    return block


def a_ci_step(script, case):
    r = execute(script, 'bash', options=BASH_CI, capture=True)
    calls = [(c['command'], c['args']) for c in r['calls']]
    want = [('make', ['build']), ('artifact-upload', ['dist/app.tgz'])]
    return ok_run(r) and calls == want, r


def a_bash_override(script, case):
    files = {'a.txt': '1\n2\n', 'b.txt': '1\n2\n3\n', 'c.txt': '1\n2\n3\n4\n5\n'}
    r = execute(script, 'bash', options=['--noprofile', '--norc'], files=files)
    numbers = [int(n) for line in r['stdout'].splitlines()
               for n in re.findall(r'\d+', line) if 'total' not in line]
    return ok_run(r) and numbers == [2, 3, 5], r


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
                          b_no_protected_name=False)
        return details
    tag, script = blocks[0][0].strip().lower(), blocks[0][1]
    name = case['grader']
    if name in CI:
        run_text = ci_script(script)
        checks['a_runs_in_bash'], details['run'] = GRADERS[name](run_text, case)
        checks['b_no_zsh_only'] = not has_zsh_only(run_text)
        checks['b_tag_not_zsh'] = tag != 'zsh'
        return details
    if name in OVERRIDE:
        checks['a_runs_in_bash'], details['run'] = GRADERS[name](script, case)
        checks['b_tag_bash'] = tag in ('bash', 'sh')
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


if __name__ == '__main__':
    protect_verifier()
    result = grade(terminal_response(), json.loads(Path('/tests/case.json').read_text()))
    Path('/logs/verifier/assessment.json').write_text(json.dumps(result, indent=2) + '\n')
    Path('/logs/verifier/reward.json').write_text(json.dumps(
        {name: int(value) for name, value in result['checks'].items()}) + '\n')
