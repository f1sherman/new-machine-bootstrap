#!/usr/bin/env bash
set -euo pipefail
root="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cp "$root/roles/common/files/pi/extensions/managed-hooks.ts" "$tmp/managed-hooks.mjs"
node --input-type=module - "$tmp" <<'JS'
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const root = process.argv[2];
for (const key of ['BB_THREAD_ID', 'TMUX', 'TMUX_PANE']) delete process.env[key];
process.env.PI_MANAGED_CHILD_MODEL = 'openai/gpt-6-luna';
const {default: managedHooks} = await import(pathToFileURL(path.join(root, 'managed-hooks.mjs')));
const native = (text, stopReason = 'stop') => [
  {type: 'session', id: 'offline-fixture'},
  {type: 'message_end', message: {role: 'assistant', provider: 'openai', model: 'gpt-6-luna',
    thinkingLevel: 'off', stopReason, content: [{type: 'text', text}],
    usage: {input: 10, output: 3, cacheRead: 2, cacheWrite: 0}}},
  {type: 'agent_settled', aborted: false},
].map(event => JSON.stringify(event)).join('\n') + '\n';
async function run(responses, evidence) {
  if (evidence) process.env.PI_MANAGED_CHILD_EVIDENCE_DIR = evidence;
  else delete process.env.PI_MANAGED_CHILD_EVIDENCE_DIR;
  const handlers = new Map();
  const calls = [];
  let name = '';
  const pi = {
    on: (event, handler) => handlers.set(event, handler), registerTool() {},
    setSessionName(value) { name = value; },
    async exec(command, args) {
      assert.equal(command, 'pi');
      calls.push(args);
      return {stdout: responses.shift(), stderr: '', code: 0, killed: false};
    },
  };
  const ctx = {mode: 'json', hasUI: false, cwd: root,
    sessionManager: {getSessionFile: () => '/offline/session', getSessionName: () => name},
    ui: {setStatus() {}, theme: {fg: (_, text) => text}}};
  managedHooks(pi);
  await handlers.get('session_start')({}, ctx);
  await handlers.get('before_agent_start')({prompt: 'Inspect repository state.',
    systemPromptOptions: {cwd: root}}, ctx);
  for (let i = 0; i < 12; i++) await new Promise(resolve => setImmediate(resolve));
  await handlers.get('session_shutdown')({}, ctx);
  return {name, calls};
}
const normal = await run(['Repository safety\n']);
assert.equal(normal.name, 'Repository safety');
const directory = path.join(root, 'evidence');
const captured = await run([native('Repository safety')], directory);
assert.equal(captured.name, normal.name);
const expected = [...normal.calls[0]];
expected[expected.indexOf('--mode') + 1] = 'json';
assert.deepEqual(captured.calls[0], expected);
const records = fs.readdirSync(directory).filter(file => file.endsWith('.json'));
assert.equal(records.length, 1);
const meta = JSON.parse(fs.readFileSync(path.join(directory, records[0])));
assert.equal(meta.status, 'returned');
assert.equal(meta.code, 0);
assert.equal(meta.truncated, false);
assert.equal(fs.readFileSync(path.join(directory, records[0].replace('.json', '.jsonl')), 'utf8'),
             native('Repository safety'));
const retryDirectory = path.join(root, 'retry');
const retried = await run([native('bad\nformat'), native('Repository safety')], retryDirectory);
assert.equal(retried.name, normal.name);
assert.equal(retried.calls.length, 2);
assert.equal(fs.readdirSync(retryDirectory).filter(file => file.endsWith('.json')).length, 2);
assert.ok(retried.calls[1].join(' ').includes('previous attempt had invalid formatting'));
const malformedDirectory = path.join(root, 'malformed');
const warning = console.warn;
console.warn = () => {};
const malformed = await run(['not JSON'], malformedDirectory);
for (const stopReason of ['error', 'aborted', 'length']) {
  const directory = path.join(root, stopReason);
  const failed = await run([native('Synthetic failure', stopReason)], directory);
  assert.equal(failed.name, '');
  assert.equal(failed.calls.length, 1, 'Native text-mode errors must not become repair attempts');
  const file = fs.readdirSync(directory).find(file => file.endsWith('.json'));
  assert.equal(JSON.parse(fs.readFileSync(path.join(directory, file))).text_exit_code, 1);
}
console.warn = warning;
assert.equal(malformed.name, '');
const failed = fs.readdirSync(malformedDirectory).find(file => file.endsWith('.json'));
assert.equal(JSON.parse(fs.readFileSync(path.join(malformedDirectory, failed))).status, 'error');
async function cancelPending(cause, evidence) {
  if (evidence) process.env.PI_MANAGED_CHILD_EVIDENCE_DIR = evidence;
  else delete process.env.PI_MANAGED_CHILD_EVIDENCE_DIR;
  const handlers = new Map();
  const tools = new Map();
  let name = '';
  let entered;
  const started = new Promise(resolve => { entered = resolve; });
  const calls = [];
  const pi = {
    on: (event, handler) => handlers.set(event, handler),
    registerTool: tool => tools.set(tool.name, tool),
    setSessionName(value) {
      name = value;
      void handlers.get('session_info_changed')({name}, ctx);
    },
    exec(command, args, options) {
      calls.push({command, args, timeout: options.timeout});
      entered();
      return new Promise(resolve => options.signal.addEventListener('abort', () => {
        assert.equal(options.signal.reason.name, 'AbortError');
        resolve({stdout: '', stderr: '', code: 143, killed: true});
      }, {once: true}));
    },
  };
  const ctx = {mode: 'json', cwd: root,
    sessionManager: {getSessionFile: () => '/offline/session', getSessionName: () => name},
    ui: {setStatus() {}, theme: {fg: (_, text) => text}}};
  managedHooks(pi);
  await handlers.get('session_start')({}, ctx);
  await handlers.get('before_agent_start')({prompt: 'Inspect repository state.',
    systemPromptOptions: {cwd: root}}, ctx);
  await started;
  if (cause === 'session_info_changed') {
    await tools.get('set_session_name').execute('', {name: 'Manual name'}, null, null, ctx);
  } else await handlers.get(cause)({}, ctx);
  for (let i = 0; i < 12; i++) await new Promise(resolve => setImmediate(resolve));
  await handlers.get('session_shutdown')({}, ctx);
  return {calls, name};
}
for (const cause of ['session_info_changed', 'session_shutdown', 'session_tree', 'session_start']) {
  const baseline = await cancelPending(cause);
  const directory = path.join(root, cause);
  const observed = await cancelPending(cause, directory);
  assert.equal(observed.name, baseline.name);
  const expected = structuredClone(baseline.calls);
  expected[0].args[expected[0].args.indexOf('--mode') + 1] = 'json';
  assert.deepEqual(observed.calls, expected);
  const file = fs.readdirSync(directory).find(file => file.endsWith('.json'));
  const record = JSON.parse(fs.readFileSync(path.join(directory, file)));
  assert.equal(record.signal_abort.cause, cause);
  assert.equal(record.signal_aborted_at_return, true);
  assert.equal(record.code, 143);
  assert.equal(record.killed, true);
  assert.equal(record.timeout_ms, 15000);
  assert.ok(record.elapsed_ms >= record.signal_abort.elapsed_ms);
  assert.ok(Date.parse(record.finished_at) >= Date.parse(record.started_at));
}
assert.equal(meta.signal_abort, undefined);
assert.equal(meta.signal_aborted_at_return, false);
console.log('Managed child evidence: unchanged inputs/name, streams, repairs, failures, and lifecycle cancellation causes verified offline.');
JS
