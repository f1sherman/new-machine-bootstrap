"""One private Unix socket per verifier. No host control or grader mounts."""
import json
import os
import socket
import struct
from socketserver import StreamRequestHandler, UnixStreamServer

from execute import execute


class Command(StreamRequestHandler):
    def handle(self):
        # A peer outside our private PID namespace has no visible PID here.
        credentials = self.connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
        if struct.unpack('3i', credentials)[0] != 0:
            return
        self.connection.settimeout(10)
        request = json.loads(self.rfile.readline(8 << 20))
        fixture = request.pop('fixture', None)
        if fixture is None:
            result = execute(**request)
        else:
            from fixture import run
            result = run(fixture, request)
        self.wfile.write(json.dumps(result).encode() + b'\n')


if __name__ == '__main__':
    assert os.getuid() == 1001
    os.umask(0o077)
    with UnixStreamServer('/exchange/execute.sock', Command) as server:
        server.serve_forever()
