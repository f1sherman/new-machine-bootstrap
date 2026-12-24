#!/bin/bash
set -euo pipefail
umask 022
exec setpriv --no-new-privs python3 -I /tests/verify.py
