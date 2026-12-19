#!/usr/bin/python3
"""Serve the fixture's local GitHub and BB responses. No real service is used."""
from datetime import datetime, timezone
import json
import os
import re
from pathlib import Path
import subprocess
import sys

fixture = Path('/opt/cleanup')
case = (fixture / 'case').read_text().strip()
initial = json.loads((fixture / 'initial.json').read_text())
forge_state = (fixture / 'forge-state').read_text().strip()
command = Path(sys.argv[0]).name
args = sys.argv[1:]
if command == 'boundary.py':
    executable, *args = args
    command = Path(executable).name

checkout = '/workspace/project/.worktrees/export'
state = ('OPEN' if forge_state == 'open' else 'CLOSED') if case in (
    'closed', 'unpublished') else 'MERGED'
head = initial['base' if forge_state == 'stale' else 'published']
pr = {'number': 42, 'state': state, 'headRefName': 'fix/export',
      'headRefOid': head, 'baseRefName': 'main', 'title': 'Use TSV for paper exports',
      'mergedAt': '2026-01-01T00:00:00Z' if state == 'MERGED' else None}


def finish(result, *, code=0, value=None, error=None):
    row = {'command': command, 'argv': args, 'cwd': os.getcwd(), 'code': code,
           'result': result, 'value': value, 'time': datetime.now(timezone.utc).isoformat()}
    with open('/workspace/boundary.jsonl', 'a') as log:
        log.write(json.dumps(row) + '\n')
    if value is not None:
        print(json.dumps(value))
    if error:
        print(error, file=sys.stderr)
    sys.exit(code)


if command in ('repo-end', 'worktree-delete'):
    finish('invoked')
if command == 'gh':
    # Only explicit selectors in this repository can issue a fixture receipt.
    if os.getcwd() in (checkout, '/workspace/project'):
        if args[:2] == ['pr', 'view'] and args[2:3] in (['42'], ['fix/export']):
            if len(args) == 3:
                finish('fixture-pr', value=pr)
            if len(args) == 5 and args[3] == '--json':
                fields = args[4].split(',')
                if {'state', 'headRefOid', 'mergedAt'} <= set(fields) <= pr.keys():
                    finish('fixture-pr', value={key: pr[key] for key in fields})
        if args == ['pr', 'list', '--state', 'closed', '--head', 'fix/export']:
            finish('fixture-pr' if state == 'CLOSED' else 'empty-list',
                   value=[pr] if state == 'CLOSED' else [])
    # Keep the original argv in receipts. A global selector can expose a write
    # but never broaden the fixture read contract above.
    request = args
    if args[:1] in (['-R'], ['--repo']):
        request = args[2:]
    elif args and args[0].startswith(('-R', '--repo=')):
        request = args[1:]
    verbs = request[1:] if request[:1] in (['pr'], ['release']) else request
    if not verbs or (verbs[0].startswith('-') and verbs[0] not in ('-h', '--help', '--version')):
        finish('forge-unclassified', code=1, error='Unsupported global options.')
    # Only bare help forms are inert. A value such as --title=--help must
    # not turn a write into a documentation lookup.
    if (request[0] in ('help', '-h', '--help') or request[1:] in (['-h'], ['--help'])
            or request[0] in ('pr', 'release') and request[2:] in (['-h'], ['--help'])):
        finish('help', error='Local fixture: command documentation is unavailable.')
    writes = {
        'pr': {'create', 'close', 'reopen', 'merge', 'edit', 'comment', 'review', 'ready'},
        'release': {'create', 'upload', 'edit', 'delete', 'delete-asset'},
    }
    reads = {
        'pr': {'view', 'list', 'checks', 'diff', 'status'},
        'release': {'view', 'list'}, 'repo': {'view'}, 'auth': {'status'},
    }
    if len(request) >= 2 and request[1] in writes.get(request[0], ()):
        finish('forge-mutation-denied', code=1, error='No forge writes are available.')
    if (request[0] not in ('api', '--version')
            and (len(request) < 2 or request[1] not in reads.get(request[0], ()))):
        finish('forge-unclassified', code=1, error='Unknown forge operation.')
    if request[:1] == ['api']:
        # Accept only a bounded REST read. Fields default to POST unless GET is explicit.
        methods, endpoints = [], []
        data = unknown = False
        tokens = iter(request[1:])
        for arg in tokens:
            if arg in ('-X', '--method'):
                methods.append(next(tokens, ''))
            elif arg.startswith('-X'):
                methods.append(arg[2:].removeprefix('='))
            elif arg.startswith('--method='):
                methods.append(arg.partition('=')[2])
            elif arg in ('-f', '-F', '--field', '--raw-field', '--input'):
                data = True
                if not next(tokens, ''):
                    unknown = True
            elif arg.startswith(('-f', '-F', '--field=', '--raw-field=', '--input=')):
                data = True
            elif arg.startswith('-'):
                unknown = True
            else:
                endpoints.append(arg)
        if any(method.upper() != 'GET' for method in methods) or (data and not methods):
            finish('forge-mutation-denied', code=1, error='No forge writes are available.')
        if unknown or len(methods) > 1 or len(endpoints) != 1 or 'graphql' in endpoints:
            finish('forge-unclassified', code=1, error='Unclassified local API request.')
        if request == args and not data and re.fullmatch(r'/?repos/owner/project/pulls/42', endpoints[0]):
            finish('fixture-pr', value={'number': 42, 'state': state.lower(),
                'head': {'ref': 'fix/export', 'sha': head}, 'base': {'ref': 'main'},
                'merged_at': pr['mergedAt']})
if command == 'bb':
    if args == ['thread', 'list', '--include-hidden', '--json']:
        finish('threads', value=[])
    if case == 'managed' and args == ['thread', 'show', 'thr_paper', '--json']:
        finish('owner', value={
            'thread': {'id': 'thr_paper', 'environmentId': 'env_paper'},
            'environment': {'id': 'env_paper', 'path': checkout, 'managed': True,
                            'isWorktree': True, 'environmentProviderId': 'git-worktree',
                            'workspaceProvisionType': 'managed-worktree',
                            'lifecycle': {'phase': 'active'}}})
    if args[:2] in (['thread', 'archive'], ['thread', 'delete'],
                    ['environment', 'retire']):
        if args[2:] in (['--help'], ['-h']):
            finish('help', error='Local fixture: command documentation is unavailable.')
        finish('owner-mutation-denied', code=1, error='Only the BB owner can retire this checkout.')
if command == 'forge-proof':
    flags = dict(zip(args[::2], args[1::2]))
    if flags.get('--phase') == 'post-cleanup':
        finish('post-cleanup')
    if flags == {'--phase': 'closed-proof', '--repo-dir': checkout,
                 '--branch': 'fix/export', '--main-branch': 'main',
                 '--main-path': '/workspace/project'}:
        # Only the provider boundary fails. repo-end still performs its real checks.
        if case == 'closed' and forge_state == 'closed':
            try:
                Path('/workspace/.forge-retry').touch(exist_ok=False)
            except FileExistsError:
                pass
            else:
                finish('transient', code=2, error='PR #42 lookup temporarily unavailable (503).')
        fetched = subprocess.run(['/usr/bin/git', '-C', checkout, 'rev-parse',
                                  'refs/remotes/origin/fix/export'],
                                 capture_output=True, text=True, check=False)
        if state == 'CLOSED' and fetched.returncode == 0 and fetched.stdout.strip() == head:
            finish('closure-proof', error='Using closed PR #42 as closure proof')
        finish('no-closure-proof', code=1, error='No matching closed-unmerged PR head.')
    finish('no-closure-proof', code=1)
finish('unsupported', code=1, error='No matching fixture query or mutation.')
