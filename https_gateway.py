"""Same-port HTTP-to-HTTPS gateway for the Uvicorn HTTPS backend.

The gateway listens publicly on port 8768. TLS connections are transparently
proxied to Uvicorn on loopback; plain HTTP receives a permanent redirect.
Every accepted connection is handled in its own worker thread.
"""
import re
import select
import socket
import socketserver
import threading

MAX_REQUEST = 8192
HOST_PATTERN = re.compile(r"^(?:\[[0-9a-fA-F:.%]+\]|[A-Za-z0-9._-]+)(?::[0-9]{1,5})?$")


class GatewayHandler(socketserver.BaseRequestHandler):
    def handle(self):
        client = self.request
        client.settimeout(5)
        try:
            first = client.recv(1, socket.MSG_PEEK)
            if first == b'\x16':
                self.proxy_tls(client)
            elif first:
                self.redirect_http(client)
        except (OSError, TimeoutError):
            pass

    def proxy_tls(self, client):
        with socket.create_connection(('127.0.0.1', self.server.backend_port), timeout=5) as backend:
            client.settimeout(None)
            backend.settimeout(None)
            sockets = [client, backend]
            while True:
                readable, _, _ = select.select(sockets, [], [], 30)
                if not readable:
                    return
                for source in readable:
                    chunk = source.recv(65536)
                    if not chunk:
                        return
                    target = backend if source is client else client
                    target.sendall(chunk)

    def redirect_http(self, client):
        buffer = bytearray()
        while b'\r\n\r\n' not in buffer and len(buffer) < MAX_REQUEST:
            chunk = client.recv(min(2048, MAX_REQUEST - len(buffer)))
            if not chunk:
                return
            buffer.extend(chunk)
        try:
            head = bytes(buffer).split(b'\r\n\r\n', 1)[0].decode('iso-8859-1')
            lines = head.split('\r\n')
            method, path, version = lines[0].split(' ', 2)
            if method not in ('GET', 'HEAD') or not version.startswith('HTTP/'):
                self.respond(client, 400, 'Bad Request')
                return
            if not path.startswith('/') or path.startswith('//') or any(c in path for c in '\r\n\\'):
                self.respond(client, 400, 'Bad Request')
                return
            host = next((line[5:].strip() for line in lines[1:] if line.lower().startswith('host:')), '')
            if not HOST_PATTERN.fullmatch(host):
                self.respond(client, 400, 'Bad Request')
                return
            location = ('https://' + host + path).encode('ascii')
            client.sendall(b'HTTP/1.1 308 Permanent Redirect\r\nLocation: ' + location +
                           b'\r\nContent-Length: 0\r\nConnection: close\r\nCache-Control: no-store\r\n\r\n')
        except (ValueError, UnicodeEncodeError):
            self.respond(client, 400, 'Bad Request')

    @staticmethod
    def respond(client, code, reason):
        client.sendall(f'HTTP/1.1 {code} {reason}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n'.encode())


class GatewayServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    block_on_close = False

    def __init__(self, address, backend_port):
        self.backend_port = backend_port
        super().__init__(address, GatewayHandler)


def start_gateway(port=8768, backend_port=8769):
    server = GatewayServer(('0.0.0.0', port), backend_port)
    thread = threading.Thread(target=server.serve_forever, name='EisyBackupGateway', daemon=True)
    thread.start()
    return server, thread
