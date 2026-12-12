"""Admission and interruption fixtures never start Harbor or provider traffic."""
from contextlib import redirect_stderr
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evals.runner import run
from evals.runner.suite import audit_restrictions


class ExecutionTests(unittest.TestCase):
    def test_live_suite_and_frozen_overrides_are_refused_before_execution(self):
        commands = [
            ['--guidance', 'example', '--pilot', '--model', 'openai/synthetic',
             '--source-ref', 'a' * 40, '--thinking', 'medium', '--output', 'tmp/forbidden', '--live'],
            ['--execute', 'tmp/missing', '--approval', 'tmp/missing', '--live', '--model', 'openai/synthetic'],
            ['--execute', 'tmp/missing', '--approval', 'tmp/missing', '--live', '--profile', 'other'],
            ['--audit', 'tmp/missing', '--profile', 'other'],
        ]
        with patch.object(run, 'execute') as execute:
            for args in commands:
                with self.subTest(args=args), patch('sys.argv', ['runner', *args]), redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as error:
                        run.main()
                    self.assertEqual(error.exception.code, 2)
            execute.assert_not_called()

    def test_interrupted_started_row_stays_incomplete_and_sealed(self):
        with tempfile.TemporaryDirectory(dir=run.ROOT / 'tmp') as temporary:
            output = Path(temporary)
            (output / 'current.md').write_text('Synthetic fixture; no provider calls.')
            run.save(output / 'restrictions.json', {'services': {}})
            manifest = {'schema_version': 1, 'owner': 'synthetic-fixture',
                'model': 'openai/synthetic', 'thinking': 'medium', 'max_turns': 12,
                'pi_version': '1.9.1', 'pi_mode': 'json', 'guidance_target': 'AGENTS.md',
                'inference_host': 'api.openai.com', 'sidecar_image': 'sha256:' + 'a' * 64,
                'image_pins': {'example': {}},
                'matrix': [{'case': 'example', 'condition': 'current', 'repeat': 0}]}
            with patch.object(run.importlib.metadata, 'version', return_value=run.HARBOR_VERSION), \
                    patch.object(run, 'docker_environment', return_value={}), \
                    patch.object(run.socket, 'getaddrinfo', return_value=[(2, 1, 6, '', ('203.0.113.1', 443))]), \
                    patch.dict(os.environ, {'OPENAI_API_KEY': 'synthetic-not-a-credential'}), \
                    patch.object(run.subprocess, 'run', side_effect=KeyboardInterrupt('Synthetic interruption')) as process:
                with self.assertRaises(KeyboardInterrupt):
                    run.execute(output, manifest, build=False)
            process.assert_called_once()
            report = json.loads((output / 'report.json').read_text())
            self.assertEqual(report['results'], [])
            self.assertEqual(report['errors'][0]['status'], 'incomplete')
            self.assertIn('KeyboardInterrupt', report['errors'][0]['error'])
            receipts = json.loads((output / 'receipts.json').read_text())
            self.assertEqual(receipts['report.json'], run.digest(output / 'report.json'))

    def test_only_the_approved_hostname_binding_can_change(self):
        with tempfile.TemporaryDirectory(dir=run.ROOT / 'tmp') as temporary:
            output = Path(temporary)
            rules = {'services': {'main': {'privileged': False}}, 'networks': {'isolated': {}}}
            run.save(output / 'approved-restrictions.json', rules)
            original = {'restrictions_sha256': run.digest(output / 'approved-restrictions.json')}
            manifest = {'inference_address': '203.0.113.1', 'inference_host': 'api.openai.com'}
            rules['services']['harbor-docker-egress-control-sidecar'] = {
                'extra_hosts': ['api.openai.com:203.0.113.1']}
            run.save(output / 'restrictions.json', rules)
            audit_restrictions(output, manifest, original)
            rules['services']['main']['privileged'] = True
            run.save(output / 'restrictions.json', rules)
            with self.assertRaisesRegex(ValueError, 'beyond'):
                audit_restrictions(output, manifest, original)


if __name__ == '__main__':
    unittest.main()
