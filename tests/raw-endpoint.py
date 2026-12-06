"""A loopback llama.cpp HTTP fixture for the raw seat integration test."""

import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import sys


class Handler(BaseHTTPRequestHandler):
    def reply(self, body):
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def record(self, body):
        with log.open("a", encoding="utf-8") as file:
            print(json.dumps([self.command, self.path, body]), file=file)

    def do_GET(self):
        self.record(None)
        if self.path != "/health":
            self.send_error(404)
            return
        self.reply({"status": "ok"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.record(body)
        if self.path != "/completion":
            self.send_error(404)
            return
        self.reply({"content": "loopback response", "stop_type": "eos"})


if __name__ == "__main__":
    log = Path(sys.argv[1])
    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
