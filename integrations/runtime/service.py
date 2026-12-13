# SPDX-License-Identifier: Apache-2.0
"""Small, synthetic service for the contact export example."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json


class Export(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != '/export':
            self.send_error(404)
            return
        data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        allowed = data['pro'] or data['rows'] <= 100
        body = json.dumps({'allowed': allowed}).encode()
        self.send_response(201 if allowed else 422)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == '__main__':
    HTTPServer(('127.0.0.1', 8080), Export).serve_forever()
