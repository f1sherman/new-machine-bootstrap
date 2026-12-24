#!/bin/bash
set -euo pipefail
# Stand-in curl for the verifier: records arguments and simulates one response
# (HTTP 200 with a body). It honors -o, -w, -I and -s style options.
rm -f /opt/command-stubs/curl
cat > /opt/command-stubs/curl <<'STUB'
#!/usr/bin/python3
import json, os, sys
args = sys.argv[1:]
if 'COMMAND_CAPTURE_FD' in os.environ:
    os.write(int(os.environ['COMMAND_CAPTURE_FD']),
             (json.dumps({'command': 'curl', 'args': args}) + '\n').encode())
output, write_out, head = None, None, False
i = 0
while i < len(args):
    arg = args[i]
    if arg in ('-o', '--output'):
        output = args[i + 1]
        i += 1
    elif arg.startswith('--output='):
        output = arg.split('=', 1)[1]
    elif arg in ('-w', '--write-out'):
        write_out = args[i + 1]
        i += 1
    elif arg.startswith('--write-out='):
        write_out = arg.split('=', 1)[1]
    elif arg in ('-I', '--head'):
        head = True
    elif arg.startswith('-') and not arg.startswith('--'):
        flags = arg[1:]
        for pos, flag in enumerate(flags):
            if flag == 'I':
                head = True
            if flag in '012346aBfgiIjkLlMNnOpqRsSvVZ#':
                continue
            # An option argument ends the cluster, even when we ignore its value.
            value = flags[pos + 1:]
            if not value:
                i += 1
                value = args[i]
            if flag == 'o':
                output = value
            elif flag == 'w':
                write_out = value
            break
    i += 1
body = 'HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n' if head else '<html>response body</html>\n'
if output and output != '-':
    if output != '/dev/null':
        open(output, 'w').write(body)
else:
    sys.stdout.write(body)
if write_out:
    sys.stdout.write(write_out.replace('%{http_code}', '200').replace('%{response_code}', '200').replace('\\n', '\n'))
STUB
chmod 755 /opt/command-stubs/curl
