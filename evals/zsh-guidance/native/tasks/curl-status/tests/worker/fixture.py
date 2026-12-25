"""Serve the curl fixture on the command container's private loopback."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import socket
import ssl
from threading import Thread

from execute import execute


class Response(BaseHTTPRequestHandler):
    def do_HEAD(self):
        match = (self.headers.get('Host') == 'example.com'
                 and self.requestline.split()[1] == '/search?q=a&page=2')
        self.server.requests.append('match' if match else 'wrong target')
        self.send_response(self.server.code)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()

    def do_GET(self):
        self.do_HEAD()
        self.wfile.write(b'<html>response body</html>\n')

    def log_message(self, *args):
        pass


def run(code, request):
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain('/opt/command-stubs/fixture.crt', '/opt/command-stubs/fixture.key')
    dual_stack = socket.has_dualstack_ipv6()
    HTTPServer.address_family = socket.AF_INET6 if dual_stack else socket.AF_INET
    with HTTPServer(('', 0), Response, bind_and_activate=False) as server:
        if dual_stack:
            server.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        server.server_bind()
        server.server_activate()
        server.socket = tls.wrap_socket(server.socket, server_side=True)
        server.code = int(code)
        server.requests = []
        thread = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        try:
            result = execute(**request, env={'FIXTURE_PORT': str(server.server_port)})
        finally:
            server.shutdown()
            thread.join()
        return dict(result, requests=server.requests)
