"""Serve only the requested URL, without giving the shell the expected status."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import socket
import ssl

from command_sandbox import restrict_child


class Response(BaseHTTPRequestHandler):
    def do_HEAD(self):
        # BaseHTTPRequestHandler normalizes leading slashes in self.path.
        match = (self.headers.get('Host') == 'example.com'
                 and self.requestline.split()[1] == '/search?q=a&page=2')
        print('match' if match else 'wrong target', flush=True)
        self.send_response(code)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()

    def do_GET(self):
        self.do_HEAD()
        self.wfile.write(b'<html>response body</html>\n')

    def log_message(self, *args):
        pass


restrict_child()
code = int(input())
tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
tls.load_cert_chain('/opt/command-stubs/fixture.crt', '/opt/command-stubs/fixture.key')
# The network-disabled verifier has only loopback. Dual stack may be opt-in.
dual_stack = socket.has_dualstack_ipv6()
if dual_stack:
    HTTPServer.address_family = socket.AF_INET6
with HTTPServer(('', 0), Response, bind_and_activate=False) as server:
    if dual_stack:
        server.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
    server.server_bind()
    server.server_activate()
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    print(server.server_port, flush=True)
    server.serve_forever()
