"""Smoke test for the ReliefKB HTTP server endpoints."""

import json
import sys
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.server import ReliefHandler


def run_server_test():
    server = ThreadingHTTPServer(("127.0.0.1", 0), ReliefHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as resp:
            assert resp.status == 200
            html = resp.read().decode("utf-8")
            assert "ReliefKB" in html

        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/evaluate?shelter=2&cash=1") as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert len(data["records"]) == 10
            assert data["stock_input"] == {"shelter": 2, "cash": 1}

        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/evaluate?shelter=-1&cash=1")
            raise AssertionError("Expected HTTP 400 for negative stock")
        except urllib.error.HTTPError as err:
            assert err.code == 400
    finally:
        server.shutdown()
        server.server_close()

    print("Server endpoint tests passed.")


if __name__ == "__main__":
    run_server_test()
