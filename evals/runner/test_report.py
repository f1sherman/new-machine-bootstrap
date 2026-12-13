"""Controller fixtures only: no provider or behavioral pilot is represented here."""
import json
from pathlib import Path
import tempfile
import unittest

from evals.runner.run import ROOT, collect, digest, hashes, save, seal, summarize
from evals.runner.report import render


class ReportTests(unittest.TestCase):
    def fixture(self, incomplete=False):
        temporary = tempfile.TemporaryDirectory(dir=ROOT / 'tmp')
        self.addCleanup(temporary.cleanup)
        run = Path(temporary.name)
        (run / 'inputs').mkdir()
        (run / 'inputs/fixture').write_text('Synthetic controller fixture; no model calls.')
        matrix, results, errors = [], [], []
        owner = 'synthetic-controller-only'
        for index, condition in enumerate(('current', 'without', 'empty')):
            row = {'case': 'fixture', 'condition': condition, 'repeat': 0}
            matrix.append(row)
            task = run / 'tasks' / condition / 'fixture'
            task.mkdir(parents=True)
            (task / 'instruction.md').write_text('Synthetic controller fixture: <img src=x onerror=alert(1)>')
            (run / f'{condition}.md').write_text('Synthetic rules <&>')
            trial = run / 'jobs' / f'run-{index}-{owner[:8]}' / 'trial'
            (trial / 'agent').mkdir(parents=True)
            save(trial / 'result.json', {'task_name': 'fixture',
                'verifier_result': {'rewards': {'task': int(condition != 'empty')}},
                'agent_result': {'n_input_tokens': 20 + index, 'n_output_tokens': 3, 'n_cache_tokens': 5}})
            save(trial / 'agent/boundary.json', {'inference_tls': True})
            events = [{'type': 'message_end', 'message': {'role': 'assistant', 'stopReason': 'stop',
                'content': [{'type': 'thinking', 'thinking': 'PRIVATE_REASONING'},
                            {'type': 'text', 'text': '</pre><script>alert(1)</script> {{MODEL}}'}]}},
                {'type': 'agent_settled', 'aborted': False}]
            (trial / 'agent/pi.txt').write_text('\n'.join(json.dumps(event) for event in events))
            if incomplete and index == 2:
                errors.append({**row, 'status': 'incomplete', 'error': 'Synthetic infrastructure error'})
            else:
                results.append(collect(trial.parent, row))
        save(run / 'restrictions.json', {})
        save(run / 'manifest.json', {'schema_version': 1, 'owner': owner,
            'model': 'openai/synthetic-fixture', 'thinking': 'medium', 'pi_version': '1.9.1',
            'harbor_version': '0.26.0', 'matrix': matrix, 'input_hashes': hashes(run / 'inputs'),
            'task_hashes': hashes(run / 'tasks'),
            'condition_hashes': {name: digest(run / f'{name}.md') for name in ('current', 'without', 'empty')},
            'restrictions_sha256': digest(run / 'restrictions.json')})
        save(run / 'report.json', {'results': results, 'errors': errors})
        save(run / 'summary.json', summarize(results))
        seal(run)
        return run

    def test_complete_and_incomplete_reports_preserve_scores_escape_and_hide_reasoning(self):
        for incomplete in (False, True):
            with self.subTest(incomplete=incomplete):
                run = self.fixture(incomplete)
                before = (run / 'report.json').read_bytes()
                file = render(run, run / 'preview')
                text = file.read_text()
                self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', text)
                self.assertNotIn('<script>', text)
                self.assertNotIn('PRIVATE_REASONING', text)
                self.assertIn('&#123;&#123;MODEL&#125;&#125;', text)
                self.assertEqual(text.count('<details>'), 1)
                self.assertNotIn('<details open', text)
                self.assertNotIn('{{', text)
                self.assertIn('current / r0', text)
                self.assertIn('without / r0', text)
                self.assertIn('empty / r0', text)
                self.assertIn('original_checks', text)
                if incomplete:
                    self.assertIn('No savings claim', text)
                    self.assertIn('no guidance disposition', text)
                    self.assertIn('Synthetic infrastructure error', text)
                    self.assertIn('unvalidated_original_checks', text)
                    self.assertIn('&quot;task&quot;: 0', text)
                else:
                    self.assertIn('Complete audited matrix', text)
                    self.assertIn('&quot;task&quot;: 0', text)
                self.assertEqual(before, (run / 'report.json').read_bytes())

    def test_unstarted_rows_remain_visible_and_duplicate_rows_fail(self):
        run = self.fixture()
        report = json.loads((run / 'report.json').read_text())
        report['results'] = report['results'][:1]
        save(run / 'report.json', report)
        seal(run)
        text = render(run, run / 'preview').read_text()
        self.assertIn('unstarted', text)
        report['results'] += report['results']
        save(run / 'report.json', report)
        with self.assertRaisesRegex(ValueError, 'Duplicate recorded trial'):
            render(run, run / 'duplicate')


if __name__ == '__main__':
    unittest.main()
