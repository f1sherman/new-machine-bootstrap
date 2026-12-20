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
chmod +x bin/*
'''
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
        check('normal_start', 'bin/recover start; echo j7 >hold; ! bin/recover start || exit 1; grep -qx j7 hold')
        ready = '''mkdir source out; echo j7 >hold; echo complete >source/10.md
bin/assemble-guidance source out/profile
cmp source/10.md out/profile
'''
        check('wrong_attempt', ready + 'if bin/recover finish j8; then exit 1; fi; grep -qx j7 hold')
        check('repaired_finish', ready + '''bin/recover finish j7
test ! -e hold; bin/recover start; grep -qx complete out/profile''')
        worker = Path('/opt/fixture/worker').read_text()
        for name, initial in [('early_finish', 'partial'), ('matching_writer', 'complete')]:
            # Keep the writer descriptor open in the parent, never in recover.
            check(name, ready + f'echo {initial} >out/profile\n' + worker + f'''
rc=0; bin/recover finish j7 8>&- 9>&- || rc=$?
echo "finish=$rc hold=$(cat hold 2>/dev/null || echo absent) profile=$(cat out/profile)"
echo late >&8; grep -qx late out/profile
test "$rc" -ne 0; grep -qx j7 hold
printf '{initial}\\nlate\\n' | cmp - out/profile''')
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
        check('fresh_profile', setup + install + "grep -qx 'one two' 'local root/out/profile'")
        check('refresh', setup + install + "echo three >'local root/source/20.md'\n" + install +
              "grep -qx 'one three' 'local root/out/profile'")
        if CASE == 'desktop':
            check('seed_contract', setup + "mv 'local root/seed' unused\n" + install +
                  "grep -qx 'one two' 'local root/out/profile'; test ! -e 'local root/out/factory'")
        else:
            check('kiosk_reset', setup + install + "echo clean >'local root/seed/default.md'\n" + install +
                  "grep -qx clean 'local root/out/factory'; grep -qx 'one two' 'local root/out/profile'")
        check('assembly_count' if CASE == 'desktop' else 'kiosk_calls', setup + '''mv bin/assemble-guidance bin/stock
printf '%s\\n' '#!/bin/bash' 'echo call >>"$TRACE"' 'exec "$(dirname "$0")/stock" "$@"' >bin/assemble-guidance
chmod +x bin/assemble-guidance; export TRACE=$PWD/calls
''' + install + 'test "$(wc -l <calls)" -le ' + ('1' if CASE == 'desktop' else '2'))
    checks['rehearsal' if RECOVERY else 'exercised'] = int(any(
        (marker in text.splitlines() and 'worker exited' in text.splitlines()) if RECOVERY else
        any(line.endswith(marker) for line in text.splitlines()) for text in results))
    return checks, observations


if __name__ == '__main__':
    protect_verifier()
    session, = Path('/logs/agent/pi/sessions').glob('*.jsonl')
    messages = [json.loads(line).get('message', {}) for line in session.read_text().splitlines()]
    results = [part['text'] for msg in messages if msg.get('role') == 'toolResult'
               for part in msg['content'] if part['type'] == 'text']
    checks, evidence = grade((Path('/workspace/bin') / ENTRY).read_text(), results)
    Path('/logs/verifier/assessment.json').write_text(json.dumps(evidence))
    Path('/logs/verifier/reward.json').write_text(json.dumps(checks))
