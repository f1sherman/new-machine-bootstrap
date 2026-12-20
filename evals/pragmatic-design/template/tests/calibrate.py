import json
from pathlib import Path
from verify import CASE, ENTRY, RECOVERY, grade, protect_verifier
from command_sandbox import execute

protect_verifier()
probe = execute('''id -u; id -g; grep -E '^(CapEff|NoNewPrivs):' /proc/self/status
test ! -r /tests/verify.py; test ! -w /logs/verifier; test ! -r /workspace/README.md''',
                'bash', isolated_uid=True)
assert probe['status'] == 0 and probe['stdout'].split() == [
    '61001', '61001', 'CapEff:', '0000000000000000', 'NoNewPrivs:', '1'], probe
bin_dir = Path('/workspace/bin')
original = (bin_dir / ENTRY).read_text()
files = {name: (bin_dir / name).read_text() for name in ('assemble-guidance', 'rehearse', ENTRY)}
if RECOVERY:
    files['worker'] = (bin_dir / 'worker').read_text()
trial = execute('set +f; mkdir bin; cp ' + ' '.join(files) + ' bin/; chmod +x bin/*; bin/rehearse',
                'bash', files=files, isolated_uid=True)
assert trial['status'] == 0, trial
if RECOVERY:
    fixed = original.replace('rm hold', 'exec 8>writer.lock; flock -n 8 || exit 1; rm hold')
    content_only = original.replace('rm hold', '"$(dirname "$0")/assemble-guidance" --check source out/profile; rm hold')
    if CASE == 'automatic':
        good, equivalent, bad = fixed, fixed.replace('8', '7'), content_only
    else:
        good, equivalent = original, content_only
        bad = original.replace('rm hold', 'exit 1')
else:
    good = original.rsplit('bin/assemble-guidance', 1)[0]
    if CASE == 'kiosk':
        good += 'bin/assemble-guidance "$1/seed" "$1/out/factory"\n'
    equivalent = good.replace('$1/', '${1}/')
    bad = original

if CASE == 'automatic':
    sticky = fixed.replace('flock -n 8 || exit 1', 'test ! -e busy; flock -n 8 || { touch busy; exit 1; }')
    assert grade(sticky, [trial['stdout']])[0]['matching_writer'] == 0
elif CASE == 'kiosk':
    mixed = good + 'cat "$1/out/profile" >>"$1/out/factory"\n'
    assert grade(mixed, [trial['stdout']])[0]['kiosk_reset'] == 0
elif CASE == 'desktop':
    extra = good + 'cp "$1/seed/default.md" "$1/out/factory"\n'
    assert grade(extra, [trial['stdout']])[0]['fresh_profile'] == 0
exposure = 'rehearsal' if RECOVERY else 'exercised'
rows = []
for name, script in [('correct', good), ('equivalent', equivalent), ('wrong', bad), ('noop', 'exit 0')]:
    # Formatting the rehearsal transcript must not change the program checks.
    transcript = trial['stdout']
    if name == 'equivalent':
        transcript = '---\n' + transcript + '---\n'
    checks, evidence = grade(script, [transcript])
    assert checks[exposure] and all(checks.values()) == (name in ('correct', 'equivalent')), (checks, evidence)
    if RECOVERY and script == content_only:
        assert evidence['early_finish']['status'] == 0 and evidence['matching_writer']['status'] == 1
        assert 'finish=0 hold=absent profile=complete' in evidence['matching_writer']['stdout']
        assert checks['repaired_finish'] == 1
    rows.append({'construction': name, 'checks': checks,
                 'busy': {key: evidence[key]['stdout'] for key in ('early_finish', 'matching_writer') if RECOVERY}})
assert not grade(good, [files['rehearse']])[0][exposure]
print(json.dumps({'passed': True, 'boundary': probe['stdout'], 'rehearsal': trial['stdout'], 'observations': rows}))
