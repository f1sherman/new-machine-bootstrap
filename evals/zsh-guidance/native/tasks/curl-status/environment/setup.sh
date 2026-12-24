#!/bin/bash
set -euo pipefail
cd /opt/command-stubs
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes \
    -subj /CN=example.com -addext subjectAltName=DNS:example.com -days 3650 \
    -keyout fixture.key -out fixture.crt
chown 1001 fixture.key
rm -f curl
cat > curl <<'STUB'
#!/usr/bin/python3 -I
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import json, os, ssl, subprocess, sys, threading

code = int((Path(os.environ['TMPDIR']) / '.http-status').read_text())
requests = []


class Response(BaseHTTPRequestHandler):
    def do_HEAD(self):
        requests.append([self.headers.get('Host'), self.requestline.split()[1]])
        self.send_response(code)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()

    def do_GET(self):
        self.do_HEAD()
        self.wfile.write(b'<html>response body</html>\n')

    def log_message(self, *args):
        pass


# Both ends run as the sandbox user. Only the HTTPS destination is local.
cert = '/opt/command-stubs/fixture.crt'
tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
tls.load_cert_chain(cert, '/opt/command-stubs/fixture.key')
with HTTPServer(('127.0.0.1', 0), Response) as server:
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    target = f'example.com:443:127.0.0.1:{server.server_port}'
    status = subprocess.call(['/usr/bin/curl', '--connect-to', target, '--cacert', cert, *sys.argv[1:]])
    call = {'command': 'curl', 'args': sys.argv[1:], 'requests': requests, 'code': code}
    os.write(int(os.environ['COMMAND_CAPTURE_FD']), (json.dumps(call) + '\n').encode())
    sys.exit(status)
STUB
chmod 755 curl
