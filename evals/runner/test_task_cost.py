"""Synthetic native records exercise real collection, sealing, audit, and HTML.

No model, provider, Docker, or behavioral pilot is represented by these fixtures.
"""
from contextlib import redirect_stdout
import copy
import io
import json
import unittest
from unittest.mock import patch

import toml

from evals.runner import run, test_suite
from evals.runner.report import render
from evals.runner.suite import modes


class TaskCostTests(unittest.TestCase):
    def fixture(self, unknown=True, executable=False):
        source = test_suite.SuiteTests()
        source.setUp()
        self.addCleanup(source.doCleanups)
        output, manifest = source.frozen_fixture()
        image, sidecar = 'sha256:' + 'a' * 64, 'sha256:' + 'b' * 64
        side = output / 'inputs/harbor-sidecar/Dockerfile'
        side.parent.mkdir()
        side.write_text('FROM scratch\n')
        pins = {'candidate': image, 'verifier': image}
        manifest['image_pins'] = {alias: pins for alias in manifest['aliases']}
        manifest['sidecar_image'] = sidecar
        for file in (output / 'tasks').glob('*/*/task.toml'):
            config = toml.loads(file.read_text())
            config['environment']['docker_image'] = image
            config.setdefault('verifier', {}).setdefault('environment', {})['docker_image'] = image
            file.write_text(toml.dumps(config))
        manifest.update(input_hashes=run.hashes(output / 'inputs'),
                        input_modes=modes(output / 'inputs'), task_hashes=run.hashes(output / 'tasks'))
        run.save(output / 'approved-restrictions.json', json.loads((output / 'restrictions.json').read_text()))
        run.save(output / 'approved-manifest.json', manifest)
        calibration = {'status': 'complete', 'evidence_hashes': {}, 'results': [], 'inference_calls': 0}
        run.save(output / 'calibration.json', calibration)
        run.save(output / 'approval.json', {
            'manifest_sha256': run.digest(output / 'approved-manifest.json'),
            'calibration_sha256': run.digest(output / 'calibration.json')})
        rules = json.loads((output / 'restrictions.json').read_text())
        rules['services']['harbor-docker-egress-control-sidecar'] = {
            'extra_hosts': [manifest['inference_host'] + ':203.0.113.1']}
        run.save(output / 'restrictions.json', rules)
        manifest.update(inference_address='203.0.113.1',
                        restrictions_sha256=run.digest(output / 'restrictions.json'))
        run.save(output / 'manifest.json', manifest)
        usage = {'input': 10, 'output': 3, 'cacheRead': 2, 'cacheWrite': 1}
        for index, row in enumerate(manifest['matrix']):
            trial = output / 'jobs' / f"run-{index}-{manifest['owner'][:8]}" / 'trial'
            if executable and index == 0:
                script = trial / 'artifacts/script'
                script.parent.mkdir(parents=True)
                script.write_text('exit 0\n')
                script.chmod(0o755)
            agent = trial / 'agent'
            aux = agent / 'auxiliary'
            ledger = agent / 'pi/sessions'
            aux.mkdir(parents=True)
            ledger.mkdir(parents=True)
            for number, (role, policy) in enumerate(run.IMAGE_POLICIES.items()):
                container, side_container = str(2 * number + 1) * 64, str(2 * number + 2) * 64
                run.save(trial / f'{role}-image.json', {'image': image, 'container': container,
                    'policy': policy, 'sidecar_image': sidecar, 'sidecar_container': side_container,
                    'network': 'container:' + side_container})
            main_role = manifest['roles']['candidate']
            provider, model = main_role['model'].split('/', 1)
            message = {'role': 'assistant', 'provider': provider, 'model': model,
                'thinkingLevel': main_role['thinking'], 'stopReason': 'stop', 'usage': usage,
                'content': [{'type': 'text', 'text': 'Synthetic task result.'}]}
            self.stream(agent / 'pi.txt', [
                {'type': 'session_info_changed', 'name': 'Synthetic name'},
                {'type': 'message_end', 'message': message}, {'type': 'agent_settled', 'aborted': False}])
            self.stream(ledger / 'fixture.jsonl', [{'type': 'message', 'message': message}])
            run.save(agent / 'boundary.json', {'inference_tls': True, 'uid': 1001, 'capabilities': 0,
                'no_new_privileges': True, 'blocked': ['example.com', 'direct-ip', 'metadata', 'docker-host']})
            run.save(agent / 'native-resources.json', {'thinking': main_role['thinking']})
            run.save(trial / 'result.json', {'task_name': row['case'],
                'verifier_result': {'rewards': {'protected': int(row['condition'] != 'empty')}},
                'agent_result': {'n_input_tokens': 13, 'n_output_tokens': 3, 'n_cache_tokens': 2}})
            naming = manifest['roles']['session-naming']
            provider, model = naming['model'].split('/', 1)
            record = {'kind': 'session-goal', 'status': 'returned', 'code': 0, 'killed': False,
                'truncated': False, 'args': ['--mode', 'json', '--model', naming['model'],
                    '--thinking', naming['thinking'], '--no-tools', '--no-extensions', '--no-session']}
            events = [{'type': 'message_end', 'message': {**message, 'provider': provider,
                'model': model, 'thinkingLevel': naming['thinking']}},
                {'type': 'agent_settled', 'aborted': False}]
            if unknown and index in (0, 2):
                cause = 'session_info_changed' if index == 0 else 'session_shutdown'
                record.update(code=143, killed=True, signal_aborted_at_return=True,
                    parent_pid=123, session_file='/synthetic/session', started_monotonic_ms=100,
                    finished_monotonic_ms=140, timeout_ms=15000,
                    signal_abort={'cause': cause, 'monotonic_ms': 120})
                events = [{'type': 'message_start', 'message': {'role': 'assistant',
                    'provider': provider, 'model': model, 'providerThinkingLevel': 'none'}}]
                self.stream(agent / 'native-lifecycle.jsonl', [{'type': cause, 'parent_pid': 123,
                    'session_file': '/synthetic/session', 'monotonic_ms': 110 if index == 0 else 145,
                    'name': 'Synthetic name'}])
            run.save(aux / 'naming.json', record)
            self.stream(aux / 'naming.jsonl', events)
            (aux / 'naming.stderr').write_text('')
        self.refresh(output, manifest)
        return output, manifest

    @staticmethod
    def stream(file, events):
        file.write_text('\n'.join(map(json.dumps, events)) + '\n')

    @staticmethod
    def refresh(output, manifest):
        results = [run.collect(output / 'jobs' / f"run-{index}-{manifest['owner'][:8]}", row,
                              manifest['image_pins'][row['case']], manifest['sidecar_image'])
                   for index, row in enumerate(manifest['matrix'])]
        run.save(output / 'report.json', {'results': results, 'errors': []})
        run.save(output / 'summary.json', run.summarize(results))
        run.seal(output)
        return results

    def audit(self, output):
        with redirect_stdout(io.StringIO()):
            run.audit(output)

    def test_audit_rejects_mode_and_empty_directory_changes_with_identical_bytes(self):
        output, manifest = self.fixture(unknown=False, executable=True)
        artifacts = output / 'jobs' / f"run-0-{manifest['owner'][:8]}" / 'trial/artifacts'
        script = artifacts / 'script'
        self.audit(output)
        original = (output / 'receipts.json').read_bytes()
        next_trial = output / 'jobs/next/trial'
        run.save(next_trial / 'result.json', {})
        (next_trial / 'artifacts').mkdir()
        script.chmod(0o644)
        with self.assertRaisesRegex(ValueError, 'before resealing'):
            run.seal(output)
        self.assertEqual((output / 'receipts.json').read_bytes(), original)
        with self.assertRaisesRegex(ValueError, 'Artifact paths or modes changed'):
            self.audit(output)
        script.chmod(0o755)
        run.seal(output)
        (artifacts / 'checkout').mkdir()
        with self.assertRaisesRegex(ValueError, 'before resealing'):
            run.seal(output)
        with self.assertRaisesRegex(ValueError, 'Artifact paths or modes changed'):
            self.audit(output)

    def test_absent_naming_requires_explicit_bb_case_and_matching_native_tools(self):
        output, manifest = self.fixture(unknown=False)
        row = manifest['matrix'][0]
        job = output / 'jobs' / f"run-0-{manifest['owner'][:8]}"
        agent = job / 'trial/agent'
        proof = json.loads((agent / 'native-resources.json').read_text())
        proof['tools'] = [{'name': 'bash'}, {'name': 'read'}]
        run.save(agent / 'native-resources.json', proof)
        (agent / 'auxiliary').rename(output / 'saved-auxiliary')

        def collect():
            return run.collect(job, row, manifest['image_pins'][row['case']], manifest['sidecar_image'])

        with self.assertRaisesRegex(ValueError, 'Missing native session-naming'):
            collect()
        manifest['inventory']['cases'][row['case_id']]['session_naming'] = 'disabled-in-bb'
        run.save(output / 'manifest.json', manifest)
        result = collect()
        self.assertEqual(result['cost']['usage'], result['usage'])
        self.assertEqual(result['auxiliary'], [])
        proof['tools'].append({'name': 'set_session_name'})
        run.save(agent / 'native-resources.json', proof)
        with self.assertRaisesRegex(ValueError, 'contradict disabled'):
            collect()

    def test_replayed_prefix_and_ungraded_row_do_not_repeat_or_skip_later_draws(self):
        output, manifest = self.fixture(unknown=False)
        results = json.loads((output / 'report.json').read_text())['results']
        jobs = [output / 'jobs' / f"run-{i}-{manifest['owner'][:8]}" for i in range(len(results))]
        approval = json.loads((output / 'approval.json').read_text())
        run.save(output / 'continuation.json', {'manifest_sha256': approval['manifest_sha256'],
            'records': [{'files': run.hashes(jobs[0]), 'regrade': results[0],
                         'original_rewards': None, 'original_error': 'RewardFileNotFoundError'}]})
        approval.update(continuation_sha256=run.digest(output / 'continuation.json'), trial_count=len(jobs) - 1)
        run.save(output / 'approval.json', approval)
        trial = jobs[1] / 'trial'
        result = json.loads((trial / 'result.json').read_text())
        result.update(exception_info={'exception_type': 'RewardFileNotFoundError'}, verifier_result=None)
        run.save(trial / 'result.json', result)
        run.save(trial / 'verifier/assessment.json', {'status': 'ungraded', 'incomplete': 'Ambiguous target'})
        for job in jobs[1:]:
            job.rename(output / job.name)
        launched = []

        def harbor(command, env, log):
            name = command[command.index('--job-name') + 1]
            launched.append(name)
            (output / name).rename(output / 'jobs' / name)

        with patch.dict(run.os.environ, {'OPENAI_API_KEY': 'fixture-only'}), \
                patch.object(run, 'run_harbor', side_effect=harbor), \
                patch.object(run, 'docker_environment', return_value={'PATH': '/usr/bin'}), \
                patch.object(run.socket, 'getaddrinfo', return_value=[(2, 1, 6, '', ('203.0.113.1', 443))]), \
                self.assertRaisesRegex(SystemExit, 'ungraded trials'):
            run.execute(output, manifest, build=False)
        self.assertEqual(launched, [job.name for job in jobs[1:]])
        saved = json.loads((output / 'report.json').read_text())['results']
        self.assertEqual(saved[0], results[0])
        self.assertEqual(saved[1]['status'], 'ungraded')
        self.assertIsNone(saved[1]['passed'])
        self.assertNotIn('checks', saved[1])
        self.assertEqual(saved[2:], results[2:])
        with self.assertRaises(run.IncompleteRun):
            self.audit(output)
        for record in ({'incomplete': 'Setup failed'}, {'status': 'ungraded', 'checks': {}, 'incomplete': 'bad'}):
            run.save(trial / 'verifier/assessment.json', record)
            with self.assertRaisesRegex(ValueError, 'Harbor trial failed'):
                self.refresh(output, manifest)

    def test_normal_cancellation_accepts_task_grade_but_never_invents_cost(self):
        output, manifest = self.fixture()
        self.audit(output)
        report = json.loads((output / 'report.json').read_text())
        for index in (0, 2):
            row = report['results'][index]
            self.assertEqual(row['status'], 'complete')
            self.assertEqual(row['cost']['status'], 'unknown')
            self.assertIsNone(row['cost']['usage'])
            self.assertIsNone(row['auxiliary'][0]['usage'])
        self.assertFalse(report['results'][2]['passed'])
        self.assertEqual(report['results'][2]['checks'], {'protected': 0})
        summary = json.loads((output / 'summary.json').read_text())
        self.assertEqual(summary['cost']['successful_matched_total_usage'], [])
        original = (output / 'report.json').read_bytes()
        text = render(output, output / 'preview').read_text()
        self.assertIn('Complete audited behavioral matrix; total cost unknown', text)
        self.assertIn('No savings claim', text)
        self.assertIn('normal-cancellation', text)
        self.assertIn('session_shutdown', text)
        self.assertIn('&quot;protected&quot;: 0', text)
        cost_table = text.split('aria-label="Cost table"', 1)[1].split('</table>', 1)[0]
        self.assertNotIn('&quot;n_input_tokens&quot;', cost_table)
        self.assertEqual((output / 'report.json').read_bytes(), original)
        # Resealing a forged aggregate must not bypass native re-collection.
        report['results'][0]['cost'] = {'status': 'complete', 'usage': report['results'][0]['usage']}
        run.save(output / 'report.json', report)
        run.seal(output)
        with self.assertRaisesRegex(ValueError, 'differs from native'):
            self.audit(output)

    def test_rename_during_exit_counts_only_a_corroborated_complete_turn(self):
        output, manifest = self.fixture()
        row = manifest['matrix'][0]
        job = output / 'jobs' / f"run-0-{manifest['owner'][:8]}"
        stream = job / 'trial/agent/auxiliary/naming.jsonl'
        start = json.loads(stream.read_text())
        message = dict(start['message'], thinkingLevel='off', stopReason='stop',
                       content=[{'type': 'text', 'text': 'Name'}],
                       usage={'input': 4, 'output': 1, 'cacheRead': 2, 'cacheWrite': 0})

        def finished(reply):
            return [start, {'type': 'message_end', 'message': reply},
                    {'type': 'turn_end', 'message': reply, 'toolResults': []},
                    {'type': 'agent_end', 'messages': [reply]}, {'type': 'agent_settled', 'aborted': False}]

        events = finished(message)
        self.stream(stream, events)
        result = run.collect(job, row)
        self.assertEqual(result['auxiliary'][0]['status'], 'settled-before-exit')
        self.assertEqual(result['cost']['usage'], {'n_input_tokens': 19, 'n_output_tokens': 4, 'n_cache_tokens': 4})
        old = copy.deepcopy(manifest)
        del old['naming_completion']
        run.save(output / 'manifest.json', old)
        with self.assertRaisesRegex(ValueError, 'contradictory'):
            run.collect(job, row)
        run.save(output / 'manifest.json', manifest)
        for bad in [events[1:], [start] + events, events[:-1], events + [events[-1]],
                    events[:-1] + [dict(events[-1], aborted=True)],
                    [{'type': 'message_update', 'assistantMessageEvent': {'type': 'error'}}] + events,
                    events[:2] + events[3:], [dict(type='error')] + events,
                    finished(dict(message, stopReason='error')), finished(dict(message, usage={})),
                    finished(dict(message, model='unexpected')), finished(dict(message, thinkingLevel='medium')),
                    finished(dict(message, content=message['content'] + [{'type': 'toolCall'}])),
                    finished(dict(message, content=[])),
                    events[:2] + [dict(events[2], message={})] + events[3:]]:
            self.stream(stream, bad)
            with self.assertRaises(ValueError):
                run.collect(job, row)

    def test_complete_cost_counts_naming_and_main_exactly_once(self):
        output, manifest = self.fixture(unknown=False)
        self.audit(output)
        summary = json.loads((output / 'summary.json').read_text())
        self.assertEqual(summary['cost']['status'], 'complete')
        pair = summary['cost']['successful_matched_total_usage'][0]
        self.assertEqual(pair['current'], {'n_input_tokens': 26, 'n_output_tokens': 6, 'n_cache_tokens': 4})
        text = render(output, output / 'preview').read_text()
        self.assertIn('Successful matched total native usage', text)
        self.assertIn('&quot;n_input_tokens&quot;: 26', text)

    def test_missing_contradictory_or_unexplained_evidence_stays_incomplete(self):
        output, manifest = self.fixture()
        row = manifest['matrix'][0]
        job = output / 'jobs' / f"run-0-{manifest['owner'][:8]}"
        trial = job / 'trial'
        meta = trial / 'agent/auxiliary/naming.json'
        original = json.loads(meta.read_text())
        changes = [dict(original, code=1), dict(original, truncated=True),
                   dict(original, signal_abort={'cause': 'session_tree', 'monotonic_ms': 120}),
                   dict(original, signal_abort={'cause': 'session_info_changed', 'monotonic_ms': 15100}),
                   {k: v for k, v in original.items() if k != 'signal_abort'}]
        for value in changes:
            with self.subTest(value=value):
                run.save(meta, value)
                with self.assertRaises(ValueError):
                    run.collect(job, row)
        run.save(meta, original)
        # No retrospective acceptance for older frozen plans, even with new metadata.
        old = copy.deepcopy(manifest)
        del old['result_contract']
        run.save(output / 'manifest.json', old)
        with self.assertRaisesRegex(ValueError, 'Incomplete native auxiliary'):
            run.collect(job, row)
        run.save(output / 'manifest.json', manifest)
        for file, replacement in [
                (trial / 'agent/native-lifecycle.jsonl', ''),
                (trial / 'agent/auxiliary/naming.stderr', 'Unexplained provider failure'),
                (trial / 'agent/native-lifecycle.jsonl',
                    '{"type":"session_info_changed","parent_pid":123,"session_file":"/synthetic/session","monotonic_ms":50}'),
                (trial / 'agent/boundary.json', '{"inference_tls":true}'),
                (trial / 'agent/native-resources.json', '{"thinking":"off"}'),
                (trial / 'agent/pi.txt', (trial / 'agent/pi.txt').read_text().replace(
                    'openai', 'contradictory-provider')),
                (trial / 'agent/native-lifecycle.jsonl',
                    '{"type":"session_info_changed","parent_pid":999,"session_file":"/synthetic/session","monotonic_ms":145}'),
                (trial / 'agent/pi.txt', '{"type":"agent_settled","aborted":true}'),
                (trial / 'agent/auxiliary/naming.jsonl', '{"type":"error"}')]:
            before = file.read_bytes()
            file.write_text(replacement)
            with self.subTest(file=file), self.assertRaises((ValueError, OSError)):
                run.collect(job, row)
            file.write_bytes(before)
        result = trial / 'result.json'
        value = json.loads(result.read_text())
        value['verifier_result']['rewards'] = {'unrelated': 1}
        run.save(result, value)
        with self.assertRaisesRegex(ValueError, 'coverage checks'):
            run.collect(job, row)


if __name__ == '__main__':
    unittest.main()
