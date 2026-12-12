"""Source-owned Pi home assembly and exact, bounded condition overlays."""
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile

from evals.runner.run import hashes, save
from evals.runner.suite import inside, read

AGENT = '.pi/agent/'
GLOBAL_PROJECTIONS = [AGENT + 'AGENTS.md', AGENT + 'AGENTS.md.d/00-base.md']


def versions(source):
    return json.loads(subprocess.check_output(['ruby', '-ryaml', '-rjson', '-e',
        'puts JSON.generate(YAML.safe_load(File.read(ARGV[0])).fetch("tool_versions"))',
        str(source / 'vars/tool_versions.yml')], text=True))


def settings(source):
    pins = versions(source)['pi_packages']
    guard = '/home/worker/.pi/agent/extensions/main-worktree-guard.ts'
    return {'hideThinkingBlock': True, 'quietStartup': True, 'collapseChangelog': True,
        'externalEditor': '/usr/bin/nvim',
        'defaultTools': ['read', 'bash', 'edit', 'write', 'grep', 'find', 'ls'],
        'showCacheMissNotices': True,
        'packages': [{'source': 'npm:pi-session-manager@' + pins['session_manager'], 'extensions': []},
                     'npm:@narumitw/pi-goal@' + pins['goal']],
        'subagents': {'agentOverrides': {role: {'subagentOnlyExtensions': [guard]}
            for role in ('worker', 'reviewer', 'delegate', 'planner', 'oracle', 'scout',
                         'context-builder', 'researcher')}}}


def home(source, profile, destination):
    for tree in profile['trees']:
        target = Path(tree['destination'])
        if target.is_absolute() or '..' in target.parts:
            raise ValueError('Unbounded profile destination')
        resource = inside(source, tree['source'])
        hashes(resource)
        shutil.copytree(resource, destination / target)
    agent = destination / '.pi/agent'
    fragments = agent / 'AGENTS.md.d'
    fragments.mkdir(parents=True)
    base_fragments = inside(source, profile['base_fragments'])
    if any(base_fragments.glob('*.md')):
        subprocess.run([str(inside(source, profile['base_assembler'])),
            str(base_fragments), str(fragments / '00-base.md')],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={**os.environ, 'TMPDIR': str(destination.parent)})
    else:
        (fragments / '00-base.md').write_bytes(b'')
    # Use both production assemblers. No deployed home participates.
    subprocess.run([str(inside(source, profile['global_assembler']))], check=True,
        env={**os.environ, 'PI_AGENT_DIR': str(agent), 'TMPDIR': str(destination.parent)},
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    save(agent / 'settings.json', settings(source))
    save(agent / 'keybindings.json', {'tui.input.newLine': ['shift+enter', 'ctrl+n']})
    agent.chmod(0o700)
    fragments.chmod(0o700)
    for file in (agent / 'settings.json', agent / 'AGENTS.md', fragments / '00-base.md'):
        file.chmod(0o600)
    links = {}
    for tree in profile['skill_trees']:
        canonical = destination / tree['canonical']
        for skill in sorted(canonical.iterdir()):
            if not skill.is_dir() or skill.name.startswith('.'):
                continue
            if 'only' in tree and skill.name not in tree['only']:
                continue
            target = AGENT + 'skills/' + skill.name
            if target in links:
                raise ValueError('Duplicate discovered skill: ' + skill.name)
            links[target] = str(skill.relative_to(destination))
    return links


def projections(profile, entry):
    source = Path(entry['source'])
    if entry['assembly'] == 'pi-base':
        if source.parent.as_posix() != profile['base_fragments'] or entry['target'] != 'AGENTS.md':
            raise ValueError('Global selector must name a direct base fragment')
        return GLOBAL_PROJECTIONS
    if entry['assembly'] != 'resource' or not entry['target'].startswith('skills/'):
        raise ValueError('Unsupported guidance assembly')
    paths = []
    for tree in profile['trees']:
        parent = Path(tree['source'])
        if source.is_relative_to(parent):
            paths.append(str(Path(tree['destination']) / source.relative_to(parent)))
    if not paths or any(not path.endswith('/SKILL.md') for path in paths):
        raise ValueError('Skill needs declared canonical projections')
    return paths


def overlay(source, profile, entry, output):
    current = output / 'current-home'
    links = home(source, profile, current)
    if ('generated_base' in profile and
            (current / GLOBAL_PROJECTIONS[1]).read_bytes() != inside(source, profile['generated_base']).read_bytes()):
        raise ValueError('Generated base differs from the production deployment input')
    paths = projections(profile, entry)
    with tempfile.TemporaryDirectory(dir=output) as scratch:
        alternative = Path(scratch) / 'source'
        shutil.copytree(source, alternative)
        selected = inside(alternative, entry['source'])
        original = selected.read_bytes()
        if entry['selector']['kind'] == 'file':
            if entry['assembly'] != 'pi-base':
                raise ValueError('Whole-skill removal needs an explicit body selector')
            selected.unlink()
        else:
            removed = inside(alternative, entry['selector']['text_file']).read_bytes()
            if original.count(removed) != 1:
                raise ValueError('Selector must match exactly once')
            changed = original.replace(removed, b'', 1)
            if entry['assembly'] == 'resource':
                header = re.match(rb'\A(?:\xef\xbb\xbf)?---\r?\n.*?\r?\n---(?:\r?\n|$)', original, re.DOTALL)
                if not header or not changed.startswith(header.group()):
                    raise ValueError('Skill ablation must preserve frontmatter')
            selected.write_bytes(changed)
        without = output / 'without-home'
        if home(alternative, profile, without) != links:
            raise ValueError('Ablation changes discovery links')
    before, after = hashes(current), hashes(without)
    changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
    if changed != set(paths):
        raise ValueError('Ablation changes unexpected projections: ' + repr(changed))
    if entry['selector']['kind'] == 'file':
        selected = output / 'selected-fragment'
        selected.mkdir()
        (selected / Path(entry['source']).name).write_bytes(original)
        compiled = output / 'selected-fragment.md'
        subprocess.run([str(inside(source, profile['base_assembler'])), str(selected), str(compiled)],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={**os.environ, 'TMPDIR': str(output)})
        removed = compiled.read_bytes()
    for name in paths:
        baseline = (current / name).read_bytes()
        if baseline.count(removed) != 1 or baseline.replace(removed, b'', 1) != (without / name).read_bytes():
            raise ValueError('Projection changes more than the selected fragment: ' + name)
    result = {}
    for condition in ('current', 'without', 'empty'):
        folder = output / 'overlays' / condition
        for name in paths:
            target = folder / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b'' if condition == 'empty' else
                ((current if condition == 'current' else without) / name).read_bytes())
        result[condition] = hashes(folder)
    # The full profile is built once. The alternate full home is controller-only.
    return {'links': links, 'projections': paths, 'conditions': result}


def dockerfile(source, profile, links):
    config = settings(source)
    packages = [item['source'] if isinstance(item, dict) else item for item in config['packages']]
    link_commands = []
    for target, canonical in sorted(links.items()):
        if any(char not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_./-' for char in target + canonical):
            raise ValueError('Unsafe generated skill link')
        link_commands.append(f'ln -s /home/worker/{canonical} /home/worker/{target}')
    return ('FROM nmb-eval-runtime\n'
        'RUN apt-get update && apt-get install -y --no-install-recommends neovim ripgrep rsync strace '
        '&& rm -rf /var/lib/apt/lists/*\n'
        'USER worker\n'
        + ''.join('RUN pi install ' + package + '\n' for package in packages)
        + 'USER root\nCOPY --chown=worker:worker home/ /home/worker/\n'
        'RUN mkdir -p /home/worker/.pi/agent/skills && '
        + ' && '.join(link_commands) + '\n'
        'ENV PATH=/home/worker/.local/bin:$PATH\n')
