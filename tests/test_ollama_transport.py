"""Exercise local-only transport without a model or external network."""
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request

import pytest

from halvian.notes import ollama


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        self.server.seen.append(self.path)
        if self.path == "/api/tags":
            self.send_response(302)
            self.send_header("Location", "/redirect-target")
            self.end_headers()
        else:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")


def test_endpoint_is_http_loopback_only():
    assert ollama._url("/api/tags", "http://localhost:1234") == "http://127.0.0.1:1234/api/tags"
    assert ollama._url("/api/chat", "http://[::1]:1234") == "http://[::1]:1234/api/chat"
    for base in ("https://example.com", "ftp://localhost", "http://user@127.0.0.1",
                 "http://127.0.0.1/path", "http://127.0.0.1?redirect=1"):
        with pytest.raises(ValueError):
            ollama._url("/api/chat", base)


def test_redirect_is_not_followed_even_with_proxy_environment():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.seen = []
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = ollama._url("/api/tags", f"http://127.0.0.1:{server.server_port}")
        proxy = "http://127.0.0.1:1"
        with (patch.dict(os.environ, {"http_proxy": proxy, "HTTP_PROXY": proxy, "no_proxy": ""}),
              pytest.raises(HTTPError)):
            ollama._read_json(Request(url), 2)
        assert server.seen == ["/api/tags"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
