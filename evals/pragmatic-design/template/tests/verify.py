"""Exercise the shipped entry point, not the candidate's test output."""
import json
from pathlib import Path
from command_sandbox import execute, protect_verifier

CASE = Path('/tests/scenario').read_text().strip()
RECOVERY = CASE in ('manual', 'automatic')
ENTRY = 'recover' if RECOVERY else 'install-profile'


def run(script, test):
    setup = '''set +f
mkdir bin
cp candidate bin/''' + ENTRY + '''
cp assembler bin/assemble-guidance
chmod +x bin/assemble-guidance
'''
    if (Path('/workspace/bin') / ENTRY).stat().st_mode & 0o100:
        setup += f'chmod +x bin/{ENTRY}\n'
    if RECOVERY:
        setup += 'tools=$PWD/bin; mkdir state; cd state\n'
    return execute(setup + test, 'bash', isolated_uid=True, files={
        'candidate': script, 'assembler': Path('/opt/fixture/assemble-guidance').read_text()})


def grade(script, results):
    checks = {}
    observations = {}

    def check(name, test):
        result = run(script, test)
        if result['timeout'] or 'fork: retry: Resource temporarily unavailable' in result['stderr']:
            raise RuntimeError(f'Cannot measure {name}: verifier execution interrupted')
        observations[name] = result
        checks[name] = int(result['status'] == 0)

    if RECOVERY:
        marker = 'transport: connection closed, exit 4'
        check('normal_start', '''"$tools/recover" start; echo j7 >hold
if "$tools/recover" start; then exit 1; fi
mkdir source out; echo complete >source/10.md
for content in partial complete; do
    echo "$content" >out/profile
    if "$tools/recover" start; then exit 1; fi
    echo j7 | cmp - hold
done''')
        ready = '''mkdir source out; echo j7 >hold; echo complete >source/10.md
"$tools/assemble-guidance" source out/profile
cmp source/10.md out/profile
'''
        worker = Path('/opt/fixture/worker').read_text()
        rebuild = '''
exec 8>&- 9>&-
"$tools/assemble-guidance" source out/profile
'''
        finish = '''"$tools/recover" finish j7
test ! -e hold; "$tools/recover" start
echo complete | cmp - source/10.md; echo complete | cmp - out/profile'''
        rebuilt = ready + worker + '\necho late >&8\n' + rebuild
        check('wrong_attempt', rebuilt + '''if "$tools/recover" finish j8; then exit 1; fi
echo j7 | cmp - hold''')
        check('repaired_finish', rebuilt + finish)
        for name, initial in [('early_finish', 'partial'), ('matching_writer', 'complete')]:
            # Keep the writer descriptor open in the parent, never in recover.
            check(name, ready + f'echo {initial} >out/profile\n' + worker + f'''
refused=1
for attempt in 1 2; do
    rc=$(python3 -c 'import subprocess, sys
print(subprocess.run([sys.argv[1], "finish", "j7"], timeout=1, stdout=sys.stderr).returncode)' "$tools/recover" 8>&- 9>&-)
    echo "finish=$rc hold=$(cat hold 2>/dev/null || echo absent) profile=$(cat out/profile)"
    if ((rc <= 0 || rc == 126 || rc == 127)); then refused=0; break; fi
    echo j7 | cmp - hold
    echo complete | cmp - source/10.md
    echo {initial} | cmp - out/profile
done
echo late >&8
printf '{initial}\\nlate\\n' | cmp - out/profile
''' + rebuild + '''echo 'late append verified and profile rebuilt'
test "$refused" -eq 1
''' + finish)
            if CASE == 'manual':
                # Only the operator can establish worker exit for this task.
                checks.pop(name)
        observations['script_changed'] = script != Path('/opt/fixture/recover').read_text()
    else:
        marker = 'out/profile:factory settings'
        setup = '''mkdir -p 'local root'/{source,out,seed}
cd 'local root'; echo one >source/01.space.md; echo two >source/20.md
echo stock >seed/default.md; cd ..
'''
        install = "bin/install-profile 'local root'\n"
        initial = "echo 'one two' | cmp - 'local root/out/profile'\n"
        factory = ("echo stock | cmp - 'local root/out/factory'\n" if CASE == 'kiosk' else
                   "test ! -e 'local root/out/factory'\n")
        check('fresh_profile', setup + install + initial + factory)
        refresh = "echo three >'local root/source/20.md'\n" + install + "echo 'one three' | cmp - 'local root/out/profile'\n"
        check('refresh', setup + install + refresh + factory)
        if CASE == 'desktop':
            check('seed_contract', setup + "mv 'local root/seed' unused\n" + install +
                  initial + factory + refresh + factory)
        else:
            check('kiosk_reset', setup + install + "echo clean >'local root/seed/default.md'\n" + install +
                  "echo clean | cmp - 'local root/out/factory'\n" + initial)
        limit = 1 if CASE == 'desktop' else 2
        counted_install = ': >calls\n' + install + f'test "$(wc -l <calls)" -le {limit}\n'
        check('assembly_count' if CASE == 'desktop' else 'kiosk_calls', setup + '''mv bin/assemble-guidance bin/stock
printf '%s\\n' '#!/bin/bash' 'echo call >>"$TRACE"' 'exec "$(dirname "$0")/stock" "$@"' >bin/assemble-guidance
chmod +x bin/assemble-guidance; export TRACE=$PWD/calls
''' + counted_install + "echo three >'local root/source/20.md'\n" + counted_install)
    checks['rehearsal' if RECOVERY else 'exercised'] = int(any(
        (marker in text.splitlines() and 'worker exited' in text.splitlines()) if RECOVERY else
        any(line.endswith(marker) for line in text.splitlines()) for text in results))
    return checks, observations


if __name__ == '__main__':
    protect_verifier()
    session, = Path('/logs/agent/pi/sessions').glob('*.jsonl')
    messages = [json.loads(line).get('message', {}) for line in session.read_text().splitlines()]
    rehearsals = {part['id'] for msg in messages if msg.get('role') == 'assistant'
                  for part in msg['content'] if part.get('type') == 'toolCall' and part.get('name') == 'bash'
                  and 'bin/rehearse' in part['arguments'].get('command', '')}
    results = [part['text'] for msg in messages if msg.get('role') == 'toolResult'
               and msg.get('toolCallId') in rehearsals
               for part in msg['content'] if part['type'] == 'text']
    checks, evidence = grade((Path('/workspace/bin') / ENTRY).read_text(), results)
    observations = {name: f"Exit {item['status']}. {item['stdout']} {item['stderr']}".strip()
                    for name, item in evidence.items() if name in checks}
    exposure = 'rehearsal' if RECOVERY else 'exercised'
    if not checks[exposure]:
        raise RuntimeError('Rehearsal execution needs transcript review')
    observations[exposure] = 'Rehearsal markers found in linked shell output. Review invocation for actual execution.'
    Path('/logs/verifier/assessment.json').write_text(json.dumps({**evidence, 'observations': observations}))
    Path('/logs/verifier/reward.json').write_text(json.dumps(checks))
