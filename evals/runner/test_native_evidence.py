"""Synthetic native protocol records exercise fail-closed usage collection."""
import json
from pathlib import Path
import tempfile
import unittest

from evals.runner.run import ROOT, save
from evals.runner.native_evidence import auxiliary, native_accounting


class NativeEvidenceTests(unittest.TestCase):
    def test_native_summaries_are_included_once_and_missing_or_extra_usage_is_refused(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'tmp') as temporary:
            trial = Path(temporary)
            folder = trial / 'agent/pi/sessions'
            folder.mkdir(parents=True)
            role = {'model': 'openai/gpt-6-luna', 'thinking': 'medium'}
            usage = {'input': 10, 'output': 3, 'cacheRead': 2, 'cacheWrite': 1}
            entries = [
                {'type': 'model_change', 'provider': 'openai', 'modelId': 'gpt-6-luna'},
                {'type': 'thinking_level_change', 'thinkingLevel': 'medium'},
                {'type': 'message', 'message': {'role': 'assistant', 'provider': 'openai',
                    'model': 'gpt-6-luna', 'thinkingLevel': 'medium', 'usage': usage}},
                {'type': 'compaction', 'id': 'synthetic-summary', 'usage': usage},
            ]
            ledger = folder / 'synthetic.jsonl'
            def write(values):
                ledger.write_text('\n'.join(map(json.dumps, values)))
            write(entries)
            save(trial / 'result.json', {'agent_result': {
                'n_input_tokens': 26, 'n_output_tokens': 6, 'n_cache_tokens': 4}})
            (trial / 'agent/pi.txt').write_text('')
            result = native_accounting(trial, role)
            self.assertEqual(result[0]['usage'], usage)
            self.assertTrue(result[0]['included_in_main_usage'])
            for last in ({**entries[-1], 'usage': None},
                         {**entries[-1], 'fromHook': True},
                         {'type': 'usage', 'kind': 'cache_warm', 'usage': usage}):
                write(entries[:-1] + [last])
                with self.assertRaises(ValueError):
                    native_accounting(trial, role)
            write(entries)
            (trial / 'agent/pi.txt').write_text('{"type":"summarization_retry_scheduled"}')
            with self.assertRaisesRegex(ValueError, 'retry usage'):
                native_accounting(trial, role)
            (trial / 'agent/pi.txt').write_text('')
            save(trial / 'result.json', {'agent_result': {
                'n_input_tokens': 13, 'n_output_tokens': 3, 'n_cache_tokens': 2}})
            with self.assertRaisesRegex(ValueError, 'differs'):
                native_accounting(trial, role)

    def test_every_attempt_needs_settlement_effective_settings_and_original_usage(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'tmp') as temporary:
            folder = Path(temporary)
            role = {'model': 'openai/gpt-6-luna', 'thinking': 'off'}
            record = {'kind': 'session-goal', 'status': 'returned', 'code': 0,
                      'killed': False, 'truncated': False,
                      'args': ['--mode', 'json', '--model', role['model'], '--thinking', 'off']}
            message = {'role': 'assistant', 'provider': 'openai', 'model': 'gpt-6-luna',
                       'thinkingLevel': 'off', 'stopReason': 'stop',
                       'usage': {'input': 10, 'output': 3, 'cacheRead': 2, 'cacheWrite': 0},
                       'content': [{'type': 'text', 'text': 'Synthetic fixture'}]}
            def stream(name, value=message, settled=True):
                events = [{'type': 'message_end', 'message': value}]
                if settled:
                    events += [{'type': 'agent_settled', 'aborted': False}]
                (folder / (name + '.jsonl')).write_text('\n'.join(map(json.dumps, events)))
            for name in ('initial', 'repair'):
                save(folder / (name + '.json'), record)
                stream(name)
            result = auxiliary(folder, role)
            self.assertEqual(len(result), 2)
            self.assertEqual(result[0]['usage'], message['usage'])
            for changed in ({**message, 'thinkingLevel': 'medium'},
                            {**message, 'provider': 'other'},
                            {**message, 'usage': {'input': 10}}):
                stream('repair', changed)
                with self.assertRaises(ValueError):
                    auxiliary(folder, role)
            stream('repair', settled=False)
            with self.assertRaisesRegex(ValueError, 'settle'):
                auxiliary(folder, role)
            stream('repair')
            save(folder / 'repair.json', {**record, 'truncated': True})
            with self.assertRaisesRegex(ValueError, 'Incomplete'):
                auxiliary(folder, role)


if __name__ == '__main__':
    unittest.main()
