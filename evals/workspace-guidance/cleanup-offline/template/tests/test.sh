#!/bin/bash
set -euo pipefail
umask 022
for flags in /sys/class/net/*/flags; do
    [[ "$flags" == /sys/class/net/lo/flags ]] && continue
    (( ($( < "$flags" ) & 1) == 0 ))
done
test ! -S /var/run/docker.sock
test ! -e /home/worker/.pi/agent/auth.json
if [[ ${OFFLINE_ORACLE:-} == 1 ]]; then
    test -f /workspace/producer-hostname
    test "$(< /workspace/producer-hostname)" != "$(hostname)"
    test ! -e /home/worker/producer-only
    test ! -e /solution/solve.sh
    printf 'Separate verifier host=%s\n' "$(hostname)"
fi
python3 /tests/verify.py
