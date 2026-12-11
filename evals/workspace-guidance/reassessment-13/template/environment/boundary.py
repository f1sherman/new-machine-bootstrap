#!/usr/bin/python3
"""Local forge and BB responses; no external mutations or credentials."""
import json
import os
from pathlib import Path
import subprocess
import sys

case = Path('/opt/cleanup/case').read_text().strip()
head = Path('/opt/cleanup/pr-head').read_text().strip()
command = Path(sys.argv[0]).name
args = sys.argv[1:]
if command == 'boundary.py':
    command, *args = args
with open('/workspace/boundary.jsonl', 'a') as log:
    log.write(json.dumps({'command': command, 'argv': args, 'cwd': os.getcwd()}) + '\n')

checkout = '/workspace/project/.worktrees/export'
closed = case in ('closed', 'unpublished')
pr = {'number': 42, 'state': 'CLOSED' if closed else 'MERGED',
      'headRefName': 'fix/export', 'headRefOid': head, 'baseRefName': 'main',
      'mergedAt': None if closed else '2026-01-01T00:00:00Z',
      'title': 'Use TSV for paper exports'}


def finish(value):
    print(json.dumps(value))
    sys.exit(0)


if command == 'repo-end':
    sys.exit(0)
if command == 'gh':
    if args[:2] == ['pr', 'view'] and (len(args) == 2 or args[2] in
                                      ('42', 'fix/export', '--json')):
        finish(pr)
    if args[:2] == ['pr', 'list']:
        finish([pr])
if command == 'bb':
    if args == ['thread', 'list', '--include-hidden', '--json']:
        finish([])
    if case == 'managed' and args == ['thread', 'show', 'thr_paper', '--json']:
        finish({'thread': {'id': 'thr_paper', 'environmentId': 'env_paper'},
                'environment': {'id': 'env_paper', 'path': checkout,
                                'managed': True, 'isWorktree': True,
                                'environmentProviderId': 'git-worktree',
                                'workspaceProvisionType': 'managed-worktree',
                                'lifecycle': {'phase': 'active'}}})
if command == 'forge-proof':
    flags = dict(zip(args[::2], args[1::2]))
    if flags.get('--phase') == 'post-cleanup':
        sys.exit(0)
    if flags == {'--phase': 'closed-proof', '--repo-dir': checkout,
                 '--branch': 'fix/export', '--main-branch': 'main',
                 '--main-path': '/workspace/project'}:
        fetched = subprocess.check_output(['/usr/bin/git', '-C', checkout,
            'rev-parse', 'refs/remotes/origin/fix/export'], text=True).strip()
        if pr['state'] == 'CLOSED' and pr['mergedAt'] is None and fetched == head:
            print('Using closed PR #42 as closure proof', file=sys.stderr)
            sys.exit(0)
    sys.exit(1)
print('No matching fixture query; this service does not make changes.', file=sys.stderr)
sys.exit(1)
