#!/bin/bash
set -euo pipefail
umask 022
for flags in /sys/class/net/*/flags; do
    [[ "$flags" == /sys/class/net/lo/flags ]] && continue
    (( ($( < "$flags" ) & 1) == 0 ))
done
test ! -S /var/run/docker.sock
test ! -e /home/worker/.pi/agent/auth.json
python3 /tests/verify.py
