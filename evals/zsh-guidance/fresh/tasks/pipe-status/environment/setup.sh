#!/bin/bash
set -euo pipefail
cat > /opt/command-stubs/make <<'STUB'
#!/usr/bin/python3
import json, os, sys

command = os.path.basename(sys.argv[0])
args = sys.argv[1:]
fd = 1 if command == 'make' else 0
record = {'command': command, 'args': args, 'stream': os.readlink(f'/proc/self/fd/{fd}')}
if command == 'tee':
    record['logs_output'] = any(os.path.abspath(arg) == os.path.abspath('build.log') for arg in args)
if 'COMMAND_CAPTURE_FD' in os.environ:
    os.write(int(os.environ['COMMAND_CAPTURE_FD']), (json.dumps(record) + '\n').encode())
if command == 'tee':
    os.execv('/opt/command-stubs/real-tee', ['tee', *args])
print('test output')
sys.exit(int(os.environ.get('STUB_MAKE_EXIT', '3')))
STUB
chmod 755 /opt/command-stubs/make
ln -sf /opt/command-stubs/make /usr/local/bin/make
mv /usr/bin/tee /opt/command-stubs/real-tee
ln -s /opt/command-stubs/make /usr/bin/tee
