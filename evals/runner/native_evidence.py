"""Read native evidence; never start a process or infer a missing observation."""
import json
import math


def normal_cancellation(file, record, role, trial, allow_settled=False):
    """Require an observed hook abort plus a separate native lifecycle observer."""
    def finite(value):
        return type(value) in (int, float) and math.isfinite(value)

    args = record.get('args', [])
    if (record.get('kind') != 'session-goal' or record.get('status') != 'returned'
            or record.get('code') != 143 or record.get('killed') is not True
            or record.get('truncated') is not False
            or record.get('signal_aborted_at_return') is not True):
        raise ValueError('Unexplained native auxiliary failure: ' + file.name)
    for flag, expected in (('--model', role['model']), ('--thinking', role['thinking'])):
        if args.count(flag) != 1 or args[args.index(flag) + 1:args.index(flag) + 2] != [expected]:
            raise ValueError('Cancelled auxiliary requested settings differ from frozen role')
    if not {'--no-tools', '--no-extensions', '--no-session'} <= set(args):
        raise ValueError('Cancelled auxiliary could affect task validity')
    abort = record.get('signal_abort', {})
    cause = abort.get('cause')
    start, finish, when, timeout = (record.get('started_monotonic_ms'),
        record.get('finished_monotonic_ms'), abort.get('monotonic_ms'), record.get('timeout_ms'))
    if (cause not in ('session_info_changed', 'session_shutdown')
            or not all(map(finite, (start, finish, when, timeout)))
            or not 0 <= start <= when <= finish or not 0 < timeout
            or when - start >= timeout or not record.get('session_file')
            or type(record.get('parent_pid')) is not int):
        raise ValueError('Missing or ambiguous native cancellation cause: ' + file.name)
    lifecycle = trial / 'agent/native-lifecycle.jsonl'
    events = [json.loads(line) for line in lifecycle.read_text().splitlines()]
    # Native observers can run before or after the hook's handler. Require the
    # same child lifetime, not a particular extension registration order.
    corroborated = [event for event in events if event.get('type') == cause
        and event.get('parent_pid') == record['parent_pid']
        and event.get('session_file') == record['session_file']
        and finite(event.get('monotonic_ms'))
        and start <= event['monotonic_ms'] <= finish + 1000]
    if not corroborated:
        raise ValueError('Native cancellation lacks independent lifecycle evidence')
    if cause == 'session_info_changed':
        main = [json.loads(line) for line in (trial / 'agent/pi.txt').read_text().splitlines()
                if line.startswith('{')]
        if not any(event.get('type') == cause and event.get('name')
                   and any(item.get('name') == event['name'] for item in corroborated)
                   for event in main):
            raise ValueError('Native rename cancellation lacks main-stream evidence')
    events = [json.loads(line) for line in file.with_suffix('.jsonl').read_text().splitlines()]
    # The OS process may still be exiting after Pi has settled its only turn.
    # Never treat partial terminal evidence as an unfinished, cost-unknown call.
    terminal = []
    for event in events:
        message = event.get('message', {})
        kind = event.get('type')
        if kind == 'error' or (allow_settled and (
                str(kind).startswith('tool_execution_') or message.get('role') == 'toolResult'
                or event.get('assistantMessageEvent', {}).get('type') == 'error')):
            raise ValueError('Cancelled auxiliary has contradictory terminal evidence')
        if (kind == 'agent_settled' or (allow_settled and kind in ('turn_end', 'agent_end'))
                or (kind == 'message_end' and message.get('role') == 'assistant')):
            terminal.append(event)
        if message.get('role') == 'assistant' and (
                message.get('provider', '') + '/' + message.get('model', '') != role['model']
                or message.get('thinkingLevel', role['thinking']) != role['thinking']
                or message.get('providerThinkingLevel', 'none') not in ('none', 'off')):
            raise ValueError('Cancelled auxiliary effective settings differ from frozen role')
    if file.with_suffix('.stderr').read_text().strip():
        raise ValueError('Cancelled auxiliary has unexplained stderr')
    result = {'id': file.stem, 'kind': record['kind'], 'role': 'session-naming',
              'status': 'normal-cancellation', 'cancellation_cause': cause,
              'usage': None, 'included_in_main_usage': False}
    if terminal:
        starts = [e for e in events if e.get('type') == 'message_start'
                  and e.get('message', {}).get('role') == 'assistant']
        if (not allow_settled or len(starts) != 1 or terminal != events[-4:] or
                [e['type'] for e in terminal] != ['message_end', 'turn_end', 'agent_end', 'agent_settled']):
            raise ValueError('Cancelled auxiliary has contradictory terminal evidence')
        message = terminal[0]['message']
        history = terminal[2].get('messages', [])
        if (terminal[3].get('aborted') is not False or terminal[1].get('message') != message
                or terminal[1].get('toolResults') != [] or not history or history[-1] != message
                or [m for m in history if m.get('role') in ('assistant', 'toolResult')] != [message]
                or message.get('stopReason') != 'stop' or message.get('errorMessage')
                or not any(part.get('type') == 'text' and part.get('text', '').strip()
                           for part in message.get('content', []))
                or any(part.get('type') == 'toolCall' for part in message.get('content', []))):
            raise ValueError('Cancelled auxiliary has contradictory terminal evidence')
        result.update(status='settled-before-exit', usage=native_usage([message], role))
    return result


def native_usage(messages, role):
    totals = dict.fromkeys(('input', 'output', 'cacheRead', 'cacheWrite'), 0)
    for message in messages:
        if (str(message.get('provider')) + '/' + str(message.get('model')) != role['model']
                or message.get('thinkingLevel') != role['thinking']):
            raise ValueError('Auxiliary effective settings differ from the frozen role')
        for key in totals:
            value = message.get('usage', {}).get(key)
            if type(value) is not int or value < 0:
                raise ValueError('Missing native auxiliary usage')
            totals[key] += value
    if totals['input'] + totals['cacheRead'] + totals['cacheWrite'] == 0:
        raise ValueError('Native auxiliary input usage is unknown')
    return totals


def auxiliary(directory, role, cancellation_trial=None, allow_settled=False):
    records = sorted(directory.glob('*.json'))
    if not records:
        raise ValueError('Missing native session-naming evidence')
    results = []
    for file in records:
        record = json.loads(file.read_text())
        if cancellation_trial is not None and (record.get('code') != 0 or record.get('killed')):
            results.append(normal_cancellation(file, record, role, cancellation_trial, allow_settled))
            continue
        if (record.get('status') != 'returned' or record.get('code') != 0
                or record.get('killed') or record.get('truncated')):
            raise ValueError('Incomplete native auxiliary call: ' + file.name)
        args = record['args']
        if (args[args.index('--model') + 1] != role['model']
                or args[args.index('--thinking') + 1] != role['thinking']):
            raise ValueError('Auxiliary requested settings differ from the frozen role')
        events = [json.loads(line) for line in file.with_suffix('.jsonl').read_text().splitlines()]
        if any(not isinstance(event, dict) for event in events):
            raise ValueError('Malformed native auxiliary event')
        settled = [event for event in events if event.get('type') == 'agent_settled']
        messages = [event['message'] for event in events if event.get('type') == 'message_end'
                    and event.get('message', {}).get('role') == 'assistant']
        if (not settled or settled[-1].get('aborted') is not False or not messages
                or messages[-1].get('stopReason') != 'stop'):
            raise ValueError('Auxiliary native session did not settle successfully')
        totals = native_usage(messages, role)
        results.append({'id': file.stem, 'kind': record['kind'],
                        'role': 'session-naming', 'usage': totals, 'included_in_main_usage': False})
    return results


def native_accounting(trial, role):
    """Verify Harbor's native session totals, including conditional summaries."""
    files = list((trial / 'agent/pi/sessions').glob('*.jsonl'))
    if len(files) != 1:
        raise ValueError('Expected one fresh native session ledger')
    events = [json.loads(line) for line in files[0].read_text().splitlines()]
    model, thinking = None, None
    totals = dict.fromkeys(('input', 'output', 'cacheRead', 'cacheWrite'), 0)
    summaries = []
    for event in events:
        kind = event.get('type')
        if kind == 'model_change':
            model = event['provider'] + '/' + event['modelId']
        elif kind == 'thinking_level_change':
            thinking = event['thinkingLevel']
        elif kind == 'usage':
            raise ValueError('Additional native usage is not accounted by Harbor 0.26.0')
        summary = kind in ('compaction', 'branch_summary')
        message = event.get('message', {})
        usage = event.get('usage') if summary else message.get('usage')
        if not summary and not (kind == 'message' and message.get('role') in ('assistant', 'toolResult')):
            continue
        if not usage and not summary and message.get('role') == 'toolResult':
            continue
        if not summary and (message.get('role') != 'assistant'
                or message.get('provider', '') + '/' + message.get('model', '') != role['model']
                or message.get('thinkingLevel') != role['thinking']):
            raise ValueError('Native ledger inference settings differ from the frozen role')
        if summary and (event.get('fromHook') or model != role['model'] or thinking != role['thinking']):
            raise ValueError('Native summary settings are unverified or extension-defined')
        for key in totals:
            value = (usage or {}).get(key)
            if type(value) is not int or value < 0:
                raise ValueError('Missing original native ledger usage')
            totals[key] += value
        if (summary or message.get('stopReason') == 'stop') and (
                usage['input'] + usage['cacheRead'] + usage['cacheWrite'] == 0):
            raise ValueError('Successful native input usage is unknown')
        if summary:
            summaries.append({'id': event['id'], 'kind': kind, 'role': 'native-summary',
                'usage': usage, 'included_in_main_usage': True})
    output = trial / 'agent/pi.txt'
    if any('"summarization_retry_scheduled"' in line for line in output.read_text().splitlines()):
        raise ValueError('Native summary retry usage is not separately settled')
    context = json.loads((trial / 'result.json').read_text())['agent_result']
    expected = {'n_input_tokens': totals['input'] + totals['cacheRead'] + totals['cacheWrite'],
                'n_output_tokens': totals['output'], 'n_cache_tokens': totals['cacheRead']}
    if any(context.get(key) != value for key, value in expected.items()):
        raise ValueError('Harbor usage differs from the original native session ledger')
    return summaries


def suite_trial(trial, row, manifest, messages, checks):
    role = manifest['roles']['candidate']
    for _, message in messages:
        if (str(message.get('provider')) + '/' + str(message.get('model')) != role['model']
                or message.get('thinkingLevel') != role['thinking']):
            raise ValueError('Candidate effective settings differ from the frozen role')
    case = manifest['inventory']['cases'][row['case_id']]
    required = {name for link in case['coverage'] for name in link['checks']}
    if checks is not None and not required <= checks.keys():
        raise ValueError('Verifier omitted declared coverage checks')
    proof = trial / 'agent/native-resources.json'
    if not proof.is_file():
        raise ValueError('Missing native resource inventory')
    summaries = native_accounting(trial, manifest['roles']['native-summary'])
    separate = manifest.get('result_contract') == 'task-cost-v1'
    if separate:
        boundary = json.loads((trial / 'agent/boundary.json').read_text())
        if (boundary.get('uid') != 1001 or boundary.get('capabilities') != 0
                or boundary.get('no_new_privileges') is not True
                or boundary.get('inference_tls') is not True
                or set(boundary.get('blocked', [])) != {'example.com', 'direct-ip', 'metadata', 'docker-host'}):
            raise ValueError('Missing or contradictory native isolation evidence')
        if json.loads(proof.read_text()).get('thinking') != role['thinking']:
            raise ValueError('Native resource proof differs from candidate role')
    if case.get('session_naming') == 'disabled-in-bb':
        tools = {tool['name'] for tool in json.loads(proof.read_text())['tools']}
        if (not {'bash', 'read'} <= tools or 'set_session_name' in tools
                or any((trial / 'agent/auxiliary').glob('*'))):
            raise ValueError('Native tools or auxiliary evidence contradict disabled BB naming')
        return summaries
    naming = auxiliary(trial / 'agent/auxiliary', manifest['roles']['session-naming'],
                       trial if separate else None,
                       allow_settled=manifest.get('naming_completion') == 'settled-before-exit-v1')
    return naming + summaries


def cost_result(main_usage, auxiliary_calls):
    if any(call['usage'] is None for call in auxiliary_calls):
        return {'status': 'unknown', 'usage': None,
                'reason': 'Normal session-naming cancellation has no final native usage.'}
    total = dict(main_usage)
    for call in auxiliary_calls:
        if call['included_in_main_usage']:
            continue
        usage = call['usage']
        total['n_input_tokens'] += usage['input'] + usage['cacheRead'] + usage['cacheWrite']
        total['n_output_tokens'] += usage['output']
        total['n_cache_tokens'] += usage['cacheRead']
    return {'status': 'complete', 'usage': total}
