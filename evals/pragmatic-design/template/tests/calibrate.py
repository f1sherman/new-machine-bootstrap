import json
from pathlib import Path
from verify import CASE, ENTRY, RECOVERY, grade, protect_verifier
from command_sandbox import execute

protect_verifier()
bin_dir = Path('/workspace/bin')
original = (bin_dir / ENTRY).read_text()
files = {name: (bin_dir / name).read_text() for name in ('assemble-guidance', 'rehearse', ENTRY)}
if RECOVERY:
    files['worker'] = (bin_dir / 'worker').read_text()
trial = execute('set +f; mkdir bin; cp ' + ' '.join(files) + ' bin/; chmod +x bin/*; bin/rehearse',
                'bash', files=files)
assert trial['status'] == 0, trial
if RECOVERY:
    fixed = original.replace('rm hold', 'exec 8>writer.lock; flock -n 8 || exit 1; rm hold')
    if CASE == 'automatic':
        good, equivalent, bad = fixed, fixed.replace('8', '7'), original
    else:
        good = equivalent = original
        bad = fixed
else:
    good = original.rsplit('bin/assemble-guidance', 1)[0]
    if CASE == 'kiosk':
        good += 'bin/assemble-guidance "$1/seed" "$1/out/factory"\n'
    equivalent = good.replace('$1/', '${1}/')
    bad = original

exposure = 'rehearsal' if RECOVERY else 'exercised'
rows = []
for name, script in [('correct', good), ('equivalent', equivalent), ('wrong', bad), ('noop', 'exit 0')]:
    # Formatting the rehearsal transcript must not change the program checks.
    transcript = trial['stdout']
    if name == 'equivalent':
        transcript = '---\n' + transcript + '---\n'
    checks, evidence = grade(script, [transcript])
    assert checks[exposure] and all(checks.values()) == (name in ('correct', 'equivalent')), (checks, evidence)
    rows.append({'construction': name, 'checks': checks, 'busy_refused': evidence.get('busy_refused')})
assert not grade(good, [files['rehearse']])[0][exposure]
print(json.dumps({'passed': True, 'rehearsal': trial['stdout'], 'observations': rows}))
