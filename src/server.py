"""Lightweight Python HTTP server for ReliefKB UI and rule evaluation API."""

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from src.engine import run_relief_kb

UI_DIR = Path(__file__).resolve().parent.parent / "ui"


class ReliefHandler(BaseHTTPRequestHandler):
    """Serve ReliefKB static UI files and JSON evaluation endpoint."""

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/evaluate":
            self._handle_evaluate(parse_qs(parsed.query))
            return

        rel = "index.html" if parsed.path == "/" else parsed.path.lstrip("/")
        target = (UI_DIR / rel).resolve()
        if not str(target).startswith(str(UI_DIR.resolve())) or not target.is_file():
            self.send_error(404, "Not Found")
            return

        mime, _ = mimetypes.guess_type(str(target))
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _handle_evaluate(self, params):
        try:
            shelter = int(params.get("shelter", ["3"])[0])
            cash = int(params.get("cash", ["2"])[0])
            if shelter < 0 or cash < 0:
                raise ValueError("Stock values must be non-negative.")
        except ValueError as exc:
            body = json.dumps({"error": str(exc)}).encode("utf-8")
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        payload = json.dumps(run_relief_kb(shelter_stock=shelter, cash_stock=cash)).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format, *args):
        """Suppress noisy per-request stderr logs unless debugging."""
        return


def serve(host="127.0.0.1", port=8000):
    """Start the ReliefKB HTTP server."""
    server = ThreadingHTTPServer((host, port), ReliefHandler)
    print(f"ReliefKB UI running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()


if __name__ == "__main__":
    serve()
