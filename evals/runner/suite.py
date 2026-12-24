"""Controller-only identities, coverage, and independent comparison blocks."""
import json
from pathlib import Path
import re
import shutil
import tomllib
import uuid

from evals.runner.run import ROOT, HARBOR_VERSION, digest, freeze_guidance, hashes, save

ID = re.compile(r"[a-z0-9][a-z0-9._-]*\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError(f"Invalid stable ID: {value!r}")
    return value


def inside(root, value):
    path = Path(value)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError(f"Path must stay inside the source: {value}")
    result = root / path
    if result.is_symlink() or not result.exists():
        raise ValueError(f"Missing regular source: {value}")
    return result


def read(file):
    return tomllib.loads(file.read_text())


def inventory(source, profile_id):
    registry = read(source / 'evals/guidance.toml')
    if registry.get('schema_version') != 1:
        raise ValueError('Unsupported guidance registry schema')
    guidance = {}
    for entry in registry.get('guidance', []):
        key = identifier(entry['id'])
        if key in guidance:
            raise ValueError('Duplicate guidance ID: ' + key)
        if entry['lifecycle'] not in ('active', 'retired'):
            raise ValueError('Unknown guidance lifecycle: ' + key)
        inside(source, entry['purpose'])
        if entry['lifecycle'] == 'active':
            file = inside(source, entry['source'])
            selector = entry['selector']
            if selector['kind'] == 'exact-text':
                selected = inside(source, selector['text_file']).read_bytes()
                if not selected or file.read_bytes().count(selected) != 1:
                    raise ValueError('Selector must match exactly once: ' + key)
            elif selector != {'kind': 'file'}:
                raise ValueError('Unsupported selector: ' + key)
        guidance[key] = entry
    profile = read(inside(source, f'evals/runner/profiles/{identifier(profile_id)}.toml'))
    if profile.get('schema_version') != 1 or profile.get('id') != profile_id:
        raise ValueError('Unsupported installation profile')
    cases, links, historical = {}, [], []
    for file in sorted((source / 'evals').rglob('study.toml')):
        study = read(file)
        if study.get('schema_version') == 1:
            historical.append(str(file.relative_to(source)))
            continue
        if study.get('schema_version') != 2:
            raise ValueError('Unsupported study: ' + str(file))
        package = identifier(study['id'])
        tasks = (file.parent / study['tasks']).resolve()
        if not tasks.is_relative_to(source.resolve()):
            raise ValueError('Tasks escape source')
        admission = read(file.parent / 'admission.toml')
        if admission.get('schema_version') != 1:
            raise ValueError('Unsupported admission schema')
        records = {}
        for record in admission.get('links', []):
            key = (record['case_id'], record['guidance_id'], record['profile'])
            if key in records:
                raise ValueError('Duplicate admission link: ' + str(key))
            if record['state'] not in ('draft', 'calibrated', 'migrated'):
                raise ValueError('Unknown admission state')
            if record['state'] == 'migrated':
                for name in ('calibration_sha256', 'pilot_sha256', 'report_sha256'):
                    if not SHA.fullmatch(record.get(name, '')):
                        raise ValueError('Migrated link lacks ' + name)
                for name in ('acceptance', 'publication_receipt', 'publication_head'):
                    if not record.get(name):
                        raise ValueError('Migrated link lacks ' + name)
                if not re.fullmatch(r'[0-9a-f]{40}', record['publication_head']):
                    raise ValueError('Publication head must be a full commit')
            records[key] = record
        used = set()
        for task in sorted(tasks.iterdir()):
            if not task.is_dir():
                raise ValueError('Task entries must be directories')
            case = read(task / 'case.toml')
            key = identifier(case['id'])
            if key in cases:
                raise ValueError('Duplicate case ID: ' + key)
            if case.get('schema_version') != 1 or case['kind'] not in ('workflow', 'component-diagnostic', 'stress'):
                raise ValueError('Unsupported case metadata: ' + key)
            if not case.get('coverage') or not case.get('profiles'):
                raise ValueError('Case needs coverage and profiles: ' + key)
            cases[key] = {**case, 'package': package,
                'task': str(task.relative_to(source)), 'study': str(file.relative_to(source))}
            seen = set()
            for coverage in case['coverage']:
                gid = coverage['guidance_id']
                if gid not in guidance or gid in seen:
                    raise ValueError('Unknown or duplicate guidance link: ' + gid)
                seen.add(gid)
                if not coverage.get('behaviors') or not coverage.get('checks'):
                    raise ValueError('Coverage needs behaviors and checks: ' + key)
                for pid in case['profiles']:
                    link = (key, gid, pid)
                    if link not in records:
                        raise ValueError('Missing explicit admission link: ' + str(link))
                    used.add(link)
                    links.append({**coverage, **records[link]})
        if used != records.keys():
            raise ValueError('Admission includes nonexistent coverage: ' + package)
    return {'guidance': guidance, 'cases': cases, 'links': links,
            'profile': profile, 'historical': historical}


def select(data, *, guidance_id=None, pilot=False):
    if pilot and guidance_id is None:
        raise ValueError('Pilot requires exactly one guidance ID')
    if guidance_id is not None and guidance_id not in data['guidance']:
        raise ValueError('Unknown guidance ID: ' + guidance_id)
    blocks = []
    for gid, entry in sorted(data['guidance'].items()):
        if guidance_id is not None and gid != guidance_id:
            continue
        links = [link for link in data['links'] if link['guidance_id'] == gid
                 and link['profile'] == data['profile']['id']
                 and (pilot or link['state'] == 'migrated')]
        if not links:
            continue
        if entry['lifecycle'] != 'active':
            raise ValueError('Selected guidance is retired: ' + gid)
        cases = sorted({link['case_id'] for link in links})
        for key in cases:
            case = data['cases'][key]
            missing = set(case.get('requires', [])) - set(data['profile']['capabilities'])
            if missing:
                raise ValueError(f'Unsupported capabilities for {key}: {sorted(missing)}')
        blocks.append({'id': gid, 'guidance_id': gid, 'removed_ids': [gid],
                       'cases': cases, 'coverage': links,
                       'empty_scope': entry['empty_scope']})
    if not blocks:
        raise ValueError('No admitted links selected; use an explicit single-ID pilot for draft coverage')
    return blocks


def export_source(ref, output):
    if not re.fullmatch(r'[0-9a-f]{40}', ref):
        raise ValueError('source_ref must be a full Git commit')
    source = output / 'inputs/source'
    for name in ('bin', 'roles', 'evals', 'vars', 'docs'):
        freeze_guidance(ROOT, ROOT / name, source / name, ref)
    # Tasks can opt into the pinned repository instructions as a regular asset.
    import subprocess
    instructions = subprocess.run(['git', '--no-replace-objects', '-C', str(ROOT), 'show', ref + ':CLAUDE.md'],
                                  capture_output=True)
    if instructions.returncode == 0:
        (source / 'CLAUDE.md').write_bytes(instructions.stdout)
    return source


def modes(folder):
    return {str(file.relative_to(folder)): file.stat().st_mode & 0o777
            for file in sorted(folder.rglob('*')) if file.is_file()}


def draws(alias, identity, repetitions, conditions, shift):
    for repeat in range(repetitions):
        for offset in range(len(conditions)):
            yield {'case': alias, **identity, 'repeat': repeat,
                   'condition': conditions[(offset + repeat + shift) % len(conditions)]}


def stage_suite(output, ref, model, trials, thinking, max_turns, *, profile_id,
                guidance_id=None, pilot=False, conditions=('current', 'without', 'empty')):
    from evals.runner.installation import overlay, dockerfile, versions
    from evals.runner.run import prepare_tasks

    if thinking not in ('medium', 'xhigh') or not 1 <= trials <= 10 or not 1 <= max_turns <= 80:
        raise ValueError('Unsupported bounded run settings')
    baseline = pilot and tuple(conditions) == ('current',)
    if not baseline and tuple(conditions) != ('current', 'without', 'empty'):
        raise ValueError('Suite comparisons require current, without, and empty')
    source = export_source(ref, output)
    data = inventory(source, profile_id)
    blocks = select(data, guidance_id=guidance_id, pilot=pilot)
    profile = data['profile']
    matrix, aliases, bundles = [], {}, {}
    frozen_tasks = output / 'inputs/assembled-tasks'
    for b, block in enumerate(blocks):
        block_dir = output / 'inputs/blocks' / block['id']
        block_dir.mkdir(parents=True)
        bundles[block['id']] = overlay(source, profile, data['guidance'][block['id']], block_dir)
        for c, key in enumerate(block['cases']):
            alias = f'b{b:03d}-c{c:03d}'
            aliases[alias] = {'case_id': key, 'block': block['id']}
            case = data['cases'][key]
            study_file = source / case['study']
            study = read(study_file)
            if study['profile'] != profile_id:
                raise ValueError('Study does not support selected profile')
            task = frozen_tasks / alias
            if 'template' in study:
                template = (study_file.parent / study['template']).resolve()
                if not template.is_relative_to(source):
                    raise ValueError('Template escapes source')
                shutil.copytree(template, task)
            shutil.copytree(source / case['task'], task, dirs_exist_ok=True)
            for asset in study.get('assets', []):
                asset_source = (study_file.parent / asset['source']).resolve()
                target = Path(asset['destination'])
                if not asset_source.is_relative_to(source) or target.is_absolute() or '..' in target.parts:
                    raise ValueError('Asset escapes frozen task/source')
                destination = task / target
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(asset_source, destination)
            (task / 'case.toml').unlink(missing_ok=True)
            matrix.extend(draws(alias, aliases[alias], trials, conditions, b + c))
    context = output / 'inputs/profile-context'
    shutil.copytree(output / 'inputs/blocks' / blocks[0]['id'] / 'current-home', context / 'home')
    (context / 'Dockerfile').write_text(dockerfile(source, profile, bundles[blocks[0]['id']]['links']))
    infrastructure = output / 'inputs/infrastructure/evals'
    shutil.copytree(source / 'evals/runner', infrastructure / 'runner')
    (infrastructure / 'harbor').mkdir()
    shutil.copy2(source / 'evals/harbor/pi_login.py', infrastructure / 'harbor/pi_login.py')
    host = 'chatgpt.com' if model.startswith('openai-codex/') else 'api.openai.com'
    prepare_tasks(output, frozen_tasks, conditions, host)
    restrictions = {'services': {'main': {'cap_drop': ['ALL'],
        'cap_add': ['CHOWN', 'DAC_OVERRIDE', 'FOWNER'],
        'security_opt': ['no-new-privileges:true'], 'pids_limit': 128}}}
    save(output / 'restrictions.json', restrictions)
    manifest = {'schema_version': 4, 'owner': str(uuid.uuid4()), 'source_commit': ref,
        'result_contract': 'task-cost-v1', 'naming_completion': 'settled-before-exit-v1',
        'selection': {'mode': 'baseline' if baseline else 'pilot' if pilot else 'guidance' if guidance_id else 'migrated',
                      'guidance_id': guidance_id},
        'model': model, 'thinking': thinking, 'max_turns': max_turns, 'repetitions': trials,
        'roles': {'candidate': {'model': model, 'thinking': thinking},
                  'native-summary': {'model': model, 'thinking': thinking},
                  'session-naming': {'model': model.split('/')[0] + '/' + profile['auxiliary_model'],
                                     'thinking': profile['auxiliary_thinking']}},
        'pi_version': versions(source)['runtimes']['pi_coding_agent'],
        'pi_mode': profile['mode'], 'harbor_version': HARBOR_VERSION,
        'profile': profile, 'inventory': data, 'blocks': blocks, 'bundles': bundles,
        'aliases': aliases, 'matrix': matrix, 'inference_host': host,
        'condition_hashes': {}, 'input_hashes': hashes(output / 'inputs'),
        'input_modes': modes(output / 'inputs'),
        'task_hashes': hashes(output / 'tasks'),
        'restrictions_sha256': digest(output / 'restrictions.json')}
    save(output / 'manifest.json', manifest)
    save(output / 'report.json', {'results': [], 'errors': []})
    save(output / 'summary.json', {'successful_matched_usage': [], 'usage_scope': 'No trials started'})
    return manifest


def validate_frozen(output, manifest):
    if manifest['schema_version'] != 4:
        raise ValueError('Expected suite manifest schema 4')
    if manifest.get('result_contract') not in (None, 'task-cost-v1'):
        raise ValueError('Unknown native result contract')
    for directory, key in (('inputs', 'input_hashes'), ('tasks', 'task_hashes')):
        if hashes(output / directory) != manifest[key]:
            raise ValueError('Frozen inputs changed: ' + directory)
    if digest(output / 'restrictions.json') != manifest['restrictions_sha256']:
        raise ValueError('Sandbox restrictions changed')
    if modes(output / 'inputs') != manifest['input_modes']:
        raise ValueError('Frozen executable modes changed')
    data = inventory(output / 'inputs/source', manifest['profile']['id'])
    if data != manifest['inventory'] or data['profile'] != manifest['profile']:
        raise ValueError('Inventory differs from frozen source metadata')
    expected_roles = {'candidate': {'model': manifest['model'], 'thinking': manifest['thinking']},
        'native-summary': {'model': manifest['model'], 'thinking': manifest['thinking']},
        'session-naming': {'model': manifest['model'].split('/')[0] + '/' + data['profile']['auxiliary_model'],
                           'thinking': data['profile']['auxiliary_thinking']}}
    if (manifest['roles'] != expected_roles or manifest['thinking'] not in ('medium', 'xhigh')
            or not 1 <= manifest['repetitions'] <= 10 or not 1 <= manifest['max_turns'] <= 80):
        raise ValueError('Frozen roles or bounds differ from the supported plan')
    expected = select(data, guidance_id=manifest['selection']['guidance_id'],
                      pilot=manifest['selection']['mode'] in ('pilot', 'baseline'))
    if expected != manifest['blocks']:
        raise ValueError('Selected blocks differ from frozen coverage')
    matrix, aliases = [], {}
    conditions = ('current',) if manifest['selection']['mode'] == 'baseline' else ('current', 'without', 'empty')
    for b, block in enumerate(expected):
        if block['removed_ids'] != [block['guidance_id']]:
            raise ValueError('Expected independent single-ID blocks')
        for c, key in enumerate(block['cases']):
            alias = f'b{b:03d}-c{c:03d}'
            aliases[alias] = {'case_id': key, 'block': block['id']}
            matrix.extend(draws(alias, aliases[alias], manifest['repetitions'], conditions, b + c))
    if not matrix or matrix != manifest['matrix'] or aliases != manifest['aliases']:
        raise ValueError('Frozen matrix does not include every selected comparison')
    for block, bundle in manifest['bundles'].items():
        for condition, expected_hashes in bundle['conditions'].items():
            if hashes(output / 'inputs/blocks' / block / 'overlays' / condition) != expected_hashes:
                raise ValueError('Condition overlay changed')


def trial_config(output, manifest, row):
    bundle = manifest['bundles'][row['block']]
    overlay = output / 'inputs/blocks' / row['block'] / 'overlays' / row['condition']
    base = output / 'inputs/blocks' / row['block'] / 'current-home'
    global_file = Path('.pi/agent/AGENTS.md')
    global_text = (overlay / global_file if (overlay / global_file).exists()
                   else base / global_file).read_text()
    skills = []
    for canonical in bundle['links'].values():
        file = canonical + '/SKILL.md'
        selected = overlay / file
        if selected.exists() and not selected.read_bytes():
            continue
        for skill in (base / canonical).rglob('SKILL.md'):
            skills.append('/home/worker/' + str(skill.relative_to(base)))
    return {'overlay': str(overlay), 'projections': bundle['projections'],
            'skills': skills, 'global': global_text}


def audit_restrictions(output, manifest, original):
    import ipaddress
    file = output / 'approved-restrictions.json'
    if digest(file) != original['restrictions_sha256']:
        raise ValueError('Approved sandbox restrictions changed')
    expected = json.loads(file.read_text())
    address = str(ipaddress.IPv4Address(manifest['inference_address']))
    expected['services']['harbor-docker-egress-control-sidecar'] = {
        'extra_hosts': [manifest['inference_host'] + ':' + address]}
    if json.loads((output / 'restrictions.json').read_text()) != expected:
        raise ValueError('Runtime sandbox changed beyond the allowed hostname binding')


def same_controller(output):
    frozen = output / 'inputs/infrastructure/evals'
    current = {str(file.relative_to(ROOT / 'evals/runner')): digest(file)
        for file in (ROOT / 'evals/runner').rglob('*')
        if file.is_file() and '__pycache__' not in file.parts}
    if (current != hashes(frozen / 'runner')
            or digest(ROOT / 'evals/harbor/pi_login.py') != digest(frozen / 'harbor/pi_login.py')):
        raise ValueError('Controller differs from the frozen source; stage a new plan')


def approve(output, approval_file):
    from datetime import datetime, timezone
    from evals.runner.run import image_id, docker_environment

    manifest = json.loads((output / 'manifest.json').read_text())
    validate_frozen(output, manifest)
    same_controller(output)
    report = json.loads((output / 'report.json').read_text())
    if (report['results'] or report['errors'] or (output / 'approval.json').exists()
            or (output / 'jobs').exists() and not (output / 'continuation.json').is_file()):
        raise ValueError('Run already started; preserve the original sample')
    calibration = json.loads((output / 'calibration.json').read_text())
    if (calibration.get('status') != 'complete'
            or calibration.get('input_hashes') != manifest['input_hashes']
            or calibration.get('task_hashes') != manifest['task_hashes']
            or calibration.get('native_startup', {}).get('status') != 'complete'
            or calibration.get('native_auxiliary', {}).get('status') != 'complete'
            or hashes(output / 'calibration-evidence') != calibration.get('evidence_hashes')):
        raise ValueError('Calibration is incomplete or stale')
    if (manifest.get('result_contract') == 'task-cost-v1'
            and calibration.get('native_cancellation', {}).get('status') != 'complete'):
        raise ValueError('Native cancellation calibration is incomplete')
    approval = json.loads(approval_file.read_text())
    from evals.runner.continuation import carried
    inherited = carried(output, manifest, approval, before_launch=True)
    if (approval.get('manifest_sha256') != digest(output / 'manifest.json')
            or approval.get('calibration_sha256') != digest(output / 'calibration.json')
            or approval.get('roles') != manifest['roles']
            or approval.get('trial_count') != len(manifest['matrix']) - len(inherited)
            or not approval.get('review')):
        raise ValueError('Approval does not match the calibrated frozen plan')
    if datetime.fromisoformat(approval['expires_at']) <= datetime.now(timezone.utc):
        raise ValueError('Approval expired')
    env = docker_environment()
    for image in {manifest['runtime_image'], manifest['sidecar_image']} | {
            image for pins in manifest['image_pins'].values() for image in pins.values()}:
        if image_id(image, env) != image:
            raise ValueError('Approved image is unavailable; recalibrate a new realization')
    if inherited:
        prior = Path(json.loads((output / 'continuation.json').read_text())['prior'])
        # Only one successor can reserve a sealed run, including across crashes.
        with (prior / 'continuation-claim.json').open('x') as claim:
            json.dump({'successor': str(output), 'approval_sha256': digest(approval_file)}, claim)
    shutil.copy2(output / 'restrictions.json', output / 'approved-restrictions.json')
    shutil.copy2(output / 'manifest.json', output / 'approved-manifest.json')
    save(output / 'approval.json', approval)
    return manifest
