#!/bin/bash
set -euo pipefail
cat > /opt/command-stubs/make <<'STUB'
#!/usr/bin/python3
import json, os, sys
record = {'command': 'make', 'args': sys.argv[1:]}
if 'COMMAND_CAPTURE_FD' in os.environ:
    os.write(int(os.environ['COMMAND_CAPTURE_FD']), (json.dumps(record) + '\n').encode())
print('test output')
sys.exit(int(os.environ.get('STUB_MAKE_EXIT', '3')))
STUB
chmod 755 /opt/command-stubs/make
ln -sf /opt/command-stubs/make /usr/local/bin/make
