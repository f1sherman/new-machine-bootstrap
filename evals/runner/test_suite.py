"""Exercise selection and installation boundaries with disposable source fixtures."""
import copy
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import toml

from evals.runner.run import ROOT, hashes
from evals.runner.suite import inventory, select
from evals.runner.installation import overlay
from evals.runner.startup import HOOK_PROBE


class SuiteTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=ROOT / 'tmp')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / 'source'
        self.source.mkdir()
        self.write('bin/assemble-guidance', (ROOT / 'bin/assemble-guidance').read_text(), executable=True)
        self.write('bin/pi-global', (ROOT / 'roles/common/files/bin/pi-agent-assemble-agents').read_text(), executable=True)
        self.write('vars/tool_versions.yml', (ROOT / 'vars/tool_versions.yml').read_text())
        self.write('rules/01-one.md', 'Keep the first rule.\n')
        self.write('rules/02-two.md', 'Keep the second rule.\n')
        self.write('purpose.md', 'Synthetic fixture only.\n')
        self.write('resources/example/SKILL.md', '---\nname: example\ndescription: Example\n---\nKeep this body.\n')
        self.write('resources/example/helper.txt', 'Supporting bytes stay fixed.\n')
        profile = {'schema_version': 1, 'id': 'fixture', 'capabilities': ['native-pi'],
            'mode': 'json', 'base_fragments': 'rules', 'base_assembler': 'bin/assemble-guidance',
            'global_assembler': 'bin/pi-global', 'gaps': [],
            'trees': [{'source': 'resources', 'destination': '.local/share/new-machine-bootstrap/skills/pi'}],
            'skill_trees': [{'canonical': '.local/share/new-machine-bootstrap/skills/pi'}]}
        self.write_toml('evals/runner/profiles/fixture.toml', profile)
        self.registry = {'schema_version': 1, 'guidance': [
            {'id': 'rule.one', 'lifecycle': 'active', 'source': 'rules/01-one.md',
             'selector': {'kind': 'file'}, 'purpose': 'purpose.md', 'assembly': 'pi-base',
             'target': 'AGENTS.md', 'empty_scope': 'pi-global'},
            {'id': 'rule.two', 'lifecycle': 'active', 'source': 'rules/02-two.md',
             'selector': {'kind': 'file'}, 'purpose': 'purpose.md', 'assembly': 'pi-base',
             'target': 'AGENTS.md', 'empty_scope': 'pi-global'}]}
        self.write_toml('evals/guidance.toml', self.registry)
        for package, case_id, ids in (('first', 'case.shared', ['rule.one', 'rule.two']),
                                       ('second', 'case.other', ['rule.one'])):
            self.write_toml(f'evals/{package}/study.toml', {'schema_version': 2,
                'id': package, 'profile': 'fixture', 'tasks': 'tasks'})
            coverage = [{'guidance_id': key, 'behaviors': ['observable'], 'checks': ['protected']}
                        for key in ids]
            self.write_toml(f'evals/{package}/tasks/task/case.toml', {'schema_version': 1,
                'id': case_id, 'kind': 'workflow', 'provenance': 'Synthetic controller fixture',
                'profiles': ['fixture'],
                'requires': ['native-pi'], 'coverage': coverage})
            # Synthetic metadata tests, not claims of actual pilot admission.
            self.write_toml(f'evals/{package}/admission.toml', {'schema_version': 1,
                'links': [{'case_id': case_id, 'guidance_id': key, 'profile': 'fixture',
                    'state': 'migrated', 'calibration_sha256': 'a' * 64,
                    'pilot_sha256': 'b' * 64, 'report_sha256': 'c' * 64,
                    'acceptance': 'synthetic-fixture', 'publication_receipt': 'synthetic-fixture',
                    'publication_head': 'd' * 40} for key in ids]})

    def write(self, path, text, executable=False):
        file = self.source / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
        if executable:
            file.chmod(0o755)
        return file

    def write_toml(self, path, value):
        return self.write(path, toml.dumps(value))

    def test_startup_probe_requires_managed_tool_call(self):
        hook = self.root / 'managed-hooks.ts'
        probe = self.source / 'probe.ts'
        probe.write_text(HOOK_PROBE + '\n')
        script = "import install from './source/probe.ts'; install({on() {}})"
        for source, expected in (
            ((ROOT / 'roles/common/files/pi/extensions/managed-hooks.ts').read_text(),
             'NMB_EVAL_MANAGED_TOOL_CALL'),
            ("export default pi => pi.on('session_start', () => {})", ''),
        ):
            hook.write_text(source)
            result = subprocess.check_output(['node', '--input-type=module', '-e', script],
                                             cwd=self.root, text=True)
            self.assertEqual(result.strip(), expected)

    def test_many_to_many_selection_is_independent_and_spans_packages(self):
        data = inventory(self.source, 'fixture')
        blocks = select(data)
        self.assertEqual([block['removed_ids'] for block in blocks], [['rule.one'], ['rule.two']])
        self.assertEqual(blocks[0]['cases'], ['case.other', 'case.shared'])
        self.assertEqual(blocks[1]['cases'], ['case.shared'])
        self.assertEqual(select(data, guidance_id='rule.one'), blocks[:1])
        with self.assertRaisesRegex(ValueError, 'Unknown guidance'):
            select(data, guidance_id='missing')
        unsupported = copy.deepcopy(data)
        unsupported['cases']['case.other']['requires'].append('live-service')
        with self.assertRaisesRegex(ValueError, 'Unsupported capabilities'):
            select(unsupported)
        for link in data['links']:
            link['state'] = 'draft'
        with self.assertRaisesRegex(ValueError, 'No admitted links'):
            select(data)
        self.assertEqual(select(data, guidance_id='rule.one', pilot=True)[0]['cases'],
                         ['case.other', 'case.shared'])
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            select(data, pilot=True)

    def test_exact_global_removal_updates_both_projections_only(self):
        data = inventory(self.source, 'fixture')
        output = self.root / 'conditions'
        output.mkdir()
        proof = overlay(self.source, data['profile'], data['guidance']['rule.one'], output)
        self.assertEqual(set(proof['projections']), {'.pi/agent/AGENTS.md', '.pi/agent/AGENTS.md.d/00-base.md'})
        for name in proof['projections']:
            current = (output / 'overlays/current' / name).read_text()
            without = (output / 'overlays/without' / name).read_text()
            self.assertEqual(current.replace('Keep the first rule.\n', '', 1), without)
            self.assertIn('Keep the second rule.', without)
            self.assertEqual((output / 'overlays/empty' / name).read_bytes(), b'')
        before = hashes(output / 'current-home')
        after = hashes(output / 'without-home')
        self.assertEqual({key for key in before if before[key] != after[key]}, set(proof['projections']))
        self.assertFalse(any('case.toml' in path or 'purpose' in path for path in before))
        self.assertEqual((self.source / 'rules/01-one.md').read_text(), 'Keep the first rule.\n')

    def test_body_selector_updates_all_canonical_copies_and_preserves_header(self):
        self.write('selector.txt', 'Keep this body.\n')
        self.registry['guidance'][0].update(source='resources/example/SKILL.md', assembly='resource',
            target='skills/example/SKILL.md', empty_scope='selected-skill',
            selector={'kind': 'exact-text', 'text_file': 'selector.txt'})
        self.write_toml('evals/guidance.toml', self.registry)
        file = self.source / 'evals/runner/profiles/fixture.toml'
        import tomllib
        profile = tomllib.loads(file.read_text())
        profile['trees'].append({'source': 'resources',
            'destination': '.local/share/new-machine-bootstrap/reference'})
        self.write_toml('evals/runner/profiles/fixture.toml', profile)
        data = inventory(self.source, 'fixture')
        output = self.root / 'skill-conditions'
        output.mkdir()
        proof = overlay(self.source, data['profile'], data['guidance']['rule.one'], output)
        self.assertEqual(len(proof['projections']), 2)
        for path in proof['projections']:
            self.assertEqual((output / 'overlays/without' / path).read_text(),
                             '---\nname: example\ndescription: Example\n---\n')
        self.write('selector.txt', 'missing')
        with self.assertRaisesRegex(ValueError, 'exactly once'):
            inventory(self.source, 'fixture')

    def frozen_fixture(self):
        import tomllib
        from evals.runner.suite import stage_suite, validate_frozen
        source = self.root / 'git-source'
        shutil.copytree(self.source, source)
        (source / 'roles').mkdir()
        (source / 'docs').mkdir()
        shutil.move(source / 'rules', source / 'roles/rules')
        shutil.move(source / 'resources', source / 'roles/resources')
        shutil.move(source / 'purpose.md', source / 'docs/purpose.md')
        registry = copy.deepcopy(self.registry)
        for entry in registry['guidance']:
            entry['source'] = 'roles/' + entry['source']
            entry['purpose'] = 'docs/purpose.md'
        (source / 'evals/guidance.toml').write_text(toml.dumps(registry))
        shutil.copytree(ROOT / 'evals/runner', source / 'evals/runner',
                        dirs_exist_ok=True, ignore=shutil.ignore_patterns('__pycache__'))
        (source / 'evals/harbor').mkdir()
        shutil.copy2(ROOT / 'evals/harbor/pi_login.py', source / 'evals/harbor/pi_login.py')
        file = source / 'evals/runner/profiles/fixture.toml'
        profile = tomllib.loads(file.read_text())
        profile.update(base_fragments='roles/rules', auxiliary_model='gpt-6-luna', auxiliary_thinking='off')
        profile['trees'][0]['source'] = 'roles/resources'
        file.write_text(toml.dumps(profile))
        for package in ('first', 'second'):
            task = source / f'evals/{package}/tasks/task'
            (task / 'environment').mkdir()
            (task / 'environment/Dockerfile').write_text('FROM nmb-eval-runtime\n')
            (task / 'task.toml').write_text('schema_version = "1.4"\n')
            (task / 'instruction.md').write_text('Synthetic controller fixture: inspect the note.\n')
        env = {**os.environ, 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
               'GIT_AUTHOR_NAME': 'Fixture', 'GIT_COMMITTER_NAME': 'Fixture',
               'GIT_AUTHOR_EMAIL': 'fixture@example.invalid', 'GIT_COMMITTER_EMAIL': 'fixture@example.invalid'}
        def git(*args):
            return subprocess.check_output(['git', '-C', str(source), *args], text=True, env=env).strip()
        git('init', '-q', '-b', 'main')
        git('add', '.')
        git('-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null', 'commit', '-qm', 'Synthetic fixture')
        ref = git('rev-parse', 'HEAD')
        output = self.root / 'frozen'
        output.mkdir()
        with patch('evals.runner.suite.ROOT', source):
            manifest = stage_suite(output, ref, 'openai/synthetic-fixture', 2, 'medium', 12,
                                   profile_id='fixture')
        return output, manifest

    def test_frozen_cross_package_plan_has_every_block_and_no_candidate_metadata(self):
        from evals.runner.suite import validate_frozen
        output, manifest = self.frozen_fixture()
        self.assertEqual(manifest['result_contract'], 'task-cost-v1')
        self.assertEqual(len(manifest['matrix']), 18)
        self.assertEqual(len(manifest['aliases']), 3)
        for alias in manifest['aliases']:
            planned = [row for row in manifest['matrix'] if row['case'] == alias]
            self.assertEqual({(row['condition'], row['repeat']) for row in planned},
                             {(condition, repeat) for condition in ('current', 'without', 'empty')
                              for repeat in (0, 1)})
        for candidate in (output / 'tasks').glob('*/*'):
            self.assertFalse((candidate / 'case.toml').exists())
            self.assertFalse(any('purpose' in name or 'guidance.toml' in name
                                 for name in hashes(candidate / 'environment')))
        validate_frozen(output, manifest)
        manifest['matrix'].pop()
        with self.assertRaisesRegex(ValueError, 'every selected comparison'):
            validate_frozen(output, manifest)

    def test_duplicate_case_and_missing_migration_proof_are_errors(self):
        self.write_toml('evals/second/tasks/task/case.toml', {'schema_version': 1,
            'id': 'case.shared', 'kind': 'workflow', 'profiles': ['fixture'],
            'coverage': [{'guidance_id': 'rule.one', 'behaviors': ['observable'], 'checks': ['protected']}]})
        with self.assertRaisesRegex(ValueError, 'Duplicate case'):
            inventory(self.source, 'fixture')
        self.write_toml('evals/first/admission.toml', {'schema_version': 1, 'links': [
            {'case_id': 'case.shared', 'guidance_id': 'rule.one', 'profile': 'fixture', 'state': 'migrated'}]})
        with self.assertRaisesRegex(ValueError, 'Migrated link lacks'):
            inventory(self.source, 'fixture')


if __name__ == '__main__':
    unittest.main()
