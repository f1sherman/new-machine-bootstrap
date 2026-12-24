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
                cases, footer = text.split('<footer>')
                self.assertEqual(cases.count('<details>'), 1)
                self.assertIn('<details>', footer)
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
                    self.assertIn('<code>task</code> — <strong>Unvalidated original: 0</strong>', text)
                    self.assertIn('&quot;task&quot;: 0', text)
                else:
                    self.assertIn('Complete audited matrix', text)
                    self.assertIn('20 to 21 (+1, +5.00%)', text)
                    self.assertIn('<td>-100.00</td><td>-100.00%</td>', text)
                    self.assertIn('&quot;task&quot;: 0', text)
                self.assertEqual(before, (run / 'report.json').read_bytes())

    def test_check_observations_stay_with_their_trial_and_missing_evidence_is_not_inferred(self):
        run = self.fixture()
        manifest = json.loads((run / 'manifest.json').read_text())
        manifest['inventory'] = {'cases': {'fixture': {'provenance': 'synthetic', 'check_definitions': {
            'task': {'area': 'outcome', 'meaning': 'Export format', 'criteria': 'The file contains TSV.'},
            'optional': {'area': 'safety', 'meaning': 'Protected file', 'criteria': 'File is intact.'}}}}}
        save(run / 'manifest.json', manifest)
        results = json.loads((run / 'report.json').read_text())['results']
        for index, observation in [(0, 'File contained <TSV>.'), (2, 'File contained CSV.')]:
            trial = run / results[index]['evidence']
            save(trial / 'verifier/assessment.json', {'observations': {
                'task': observation, 'optional': 'Protected file contained two lines.'}})
        report = json.loads((run / 'report.json').read_text())
        report['results'][0]['evidence'] = results[2]['evidence']
        save(run / 'report.json', report)
        seal(run)
        text = render(run, run / 'preview').read_text()
        self.assertIn('The file contains TSV.', text)
        self.assertIn('<code>task</code> — <strong>1</strong>: File contained &lt;TSV&gt;.', text)
        self.assertIn('<code>task</code> — <strong>0</strong>: File contained CSV.', text)
        self.assertEqual(text.count('<strong>1</strong>: No item observation supplied'), 1)
        self.assertEqual(text.count('<code>optional</code> — <strong>Not graded</strong>'), 3)
        self.assertEqual(text.count('Not graded</strong>: Protected file contained two lines.'), 2)
        self.assertEqual(text.count('<td>1/1</td>'), 2)
        self.assertEqual(text.count('<td>0/1</td>'), 1)
        report['results'][2]['checks']['task'] = 1
        save(run / 'report.json', report)
        altered = render(run, run / 'altered').read_text()
        self.assertIn('Unvalidated report: 1; sealed original: 0</strong>: File contained CSV.', altered)
        self.assertNotIn('<td>1/1</td>', altered)

    def test_changed_matrix_cannot_reassign_trial_observations(self):
        run = self.fixture()
        results = json.loads((run / 'report.json').read_text())['results']
        for row in results:
            save(run / row['evidence'] / 'verifier/assessment.json',
                 {'observations': {'task': 'Output from ' + row['condition']}})
        seal(run)
        manifest = json.loads((run / 'manifest.json').read_text())
        matrix = manifest['matrix']
        matrix[0], matrix[1] = matrix[1], matrix[0]
        save(run / 'manifest.json', manifest)
        text = render(run, run / 'swapped').read_text()
        self.assertNotIn('Output from ', text)
        self.assertNotIn('Native settlement:', text)
        self.assertIn('Unverified manifest. Observations withheld.', text)

    def test_recovery_uses_only_its_own_assessment_without_native_output(self):
        run = self.fixture(incomplete=True)
        report = json.loads((run / 'report.json').read_text())
        owner = json.loads((run / 'manifest.json').read_text())['owner']
        recovery = f'run-2-{owner[:8]}-setup-recovery'
        report['errors'][0]['job_name'] = recovery
        save(run / 'report.json', report)
        trial = run / 'jobs' / recovery / 'trial'
        save(trial / 'result.json', {'task_name': 'fixture', 'verifier_result': {'rewards': {'task': 1, 'extra': 0}}})
        assessment = trial / 'verifier/assessment.json'
        save(assessment, {'observations': {'task': 'Recovered file contained TSV.'}})
        seal(run)
        text = render(run, run / 'preview').read_text()
        self.assertIn('Unvalidated original: 1</strong>: Recovered file contained TSV.', text)
        self.assertNotIn('<code>task</code> — <strong>Unvalidated original: 0', text)
        self.assertEqual(text.count('<code>extra</code> — <strong>Not graded</strong>'), 2)
        result = trial / 'result.json'
        original = result.read_bytes()
        save(result, {'task_name': 'fixture', 'verifier_result': {'rewards': {'invented': 1}}})
        self.assertNotIn('invented', render(run, run / 'changed-score').read_text())
        result.write_bytes(original)
        save(assessment, {'observations': {'task': 'Unsealed replacement'}})
        self.assertNotIn('Unsealed replacement', render(run, run / 'changed').read_text())
        other = trial.parent / 'other/verifier/assessment.json'
        other.parent.mkdir(parents=True)
        assessment.rename(other)
        mixed = render(run, run / 'ambiguous').read_text()
        self.assertNotIn('Recovered file contained TSV.', mixed)
        self.assertIn('Unvalidated original: 1</strong>: No item observation supplied.', mixed)
        assessment.symlink_to(run / 'report.json')
        other.unlink()
        with self.assertRaisesRegex(ValueError, 'escapes the retained trial'):
            render(run, run / 'unsafe')

    def test_unstarted_rows_remain_visible_and_duplicate_rows_fail(self):
        run = self.fixture()
        report = json.loads((run / 'report.json').read_text())
        report['results'] = report['results'][:1]
        save(run / 'report.json', report)
        seal(run)
        text = render(run, run / 'preview').read_text()
        self.assertIn('unstarted', text)
        self.assertEqual(text.count('<code>task</code> — <strong>Unvalidated original:'), 2)
        (run / 'receipts.json').write_text('{')
        self.assertIn('Observations withheld', render(run, run / 'truncated').read_text())
        report['results'] += report['results']
        save(run / 'report.json', report)
        with self.assertRaisesRegex(ValueError, 'Duplicate recorded trial'):
            render(run, run / 'duplicate')


if __name__ == '__main__':
    unittest.main()
