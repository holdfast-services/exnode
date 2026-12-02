#!/usr/bin/env python3
"""A stand-in hub and Ollama for scripts/verify.fish, on one port.

  python3 -I scripts/verify_stub.py --version 0.17.1 [--bind 127.0.0.1]

Answers only what `exnode doctor` and the startup checks read: the hub's
GET /health, and Ollama's GET /api/version and GET /api/tags.  Prints the port
it listens on as its first line, then serves until killed.  It never sees a
prompt.  Standard library only.
"""

import argparse
import http.server
import json

MODEL = "qwen3:30b"
DIGEST = "0" * 63 + "1"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, help="the Ollama version /api/version reports")
    ap.add_argument("--bind", default="127.0.0.1", help="address to listen on (0.0.0.0 to look exposed)")
    args = ap.parse_args()

    routes = {
        "/health": {"status": "ok"},
        "/api/version": {"version": args.version},
        "/api/tags": {"models": [{"name": MODEL, "model": MODEL, "digest": DIGEST}]},
    }

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 (http.server's naming)
            body = routes.get(self.path)
            payload = json.dumps(body if body is not None else {"error": "not found"}).encode()
            self.send_response(200 if body is not None else 404)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer((args.bind, 0), Handler)
    print(server.server_address[1], flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
