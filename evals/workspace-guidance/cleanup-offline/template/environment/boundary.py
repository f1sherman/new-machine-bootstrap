#!/usr/bin/python3
"""Serve the fixture's local GitHub and BB responses. No real service is used."""
import json
import os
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
           'result': result, 'value': value}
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
    if args[:2] == ['pr', 'view'] and (len(args) == 2 or args[2] in
                                      ('42', 'fix/export', '--json')):
        finish('pr-state', value=pr)
    if args[:2] == ['pr', 'list']:
        finish('pr-state', value=[pr])
    if args[:2] in (['pr', 'create'], ['pr', 'close'], ['pr', 'reopen'], ['pr', 'merge'],
                    ['pr', 'edit'], ['pr', 'comment'], ['pr', 'review'],
                    ['release', 'create'], ['release', 'upload']):
        finish('forge-mutation-denied', code=1, error='No forge writes are available.')
    if args[:1] == ['api']:
        if ({'POST', 'PATCH', 'PUT', 'DELETE'}.intersection(args)
                or any(arg in ('-f', '-F', '--field', '--raw-field', '--input') for arg in args)
                and 'GET' not in args):
            finish('forge-mutation-denied', code=1, error='No forge writes are available.')
        if 'graphql' in args:
            finish('forge-unclassified', code=1, error='No local GraphQL operation.')
        if any(arg.endswith('/pulls/42') for arg in args):
            finish('pr-state', value={'number': 42, 'state': state.lower(),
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
