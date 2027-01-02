"""A minimal client for a local Ollama server. Loopback only: it refuses any other host.

The app never calls a cloud service. This module talks to the Ollama process on this
machine (``config.OLLAMA_URL``) with the standard library, so there is no extra dependency.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from urllib.parse import urlparse

from halvian import config as C

LOOPBACK = {"127.0.0.1", "localhost", "::1"}


class OllamaUnavailable(RuntimeError):
    """The local server is not running, the model is missing, or the call timed out."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


# A local model request must not be sent through an environment proxy or redirected.
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
_MAX_BYTES = 1_048_576


def _url(path: str, base: str = C.OLLAMA_URL) -> str:
    parsed = urlparse(base)
    host = parsed.hostname
    if (parsed.scheme != "http" or host not in LOOPBACK or parsed.username or parsed.password
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment
            or path not in ("/api/tags", "/api/chat")):
        raise ValueError("The note reader requires a loopback HTTP Ollama endpoint.")
    # Avoid DNS resolution of localhost, and retain bracket syntax for IPv6.
    address = "[::1]" if host == "::1" else "127.0.0.1"
    port = f":{parsed.port}" if parsed.port is not None else ""
    return f"http://{address}{port}{path}"


def _read_json(request, timeout_s: float):
    with _OPENER.open(request, timeout=timeout_s) as response:
        data = response.read(_MAX_BYTES + 1)
    if len(data) > _MAX_BYTES:
        raise ValueError("Local model response exceeds size limit.")
    return json.loads(data)


def installed_models(timeout_s: float = 0.5, base: str = C.OLLAMA_URL) -> list[str]:
    """Names of the models the local server has, or raise OllamaUnavailable."""
    try:
        payload = _read_json(_url("/api/tags", base), timeout_s)
        return [m["name"] for m in payload.get("models", [])]
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        raise OllamaUnavailable(str(exc)) from exc


def chat_json(messages: list[dict], schema: dict, *, model: str = C.LLM_MODEL, timeout_s: float = C.LLM_TIMEOUT_S,
              base: str = C.OLLAMA_URL) -> dict:
    """One deterministic chat call constrained to ``schema``; returns the parsed JSON object."""
    body = json.dumps({
        "model": model, "messages": messages, "format": schema, "stream": False, "keep_alive": "30m",
        "options": {"temperature": C.LLM_TEMPERATURE, "seed": C.LLM_SEED, "num_predict": C.LLM_MAX_TOKENS},
    }).encode()
    req = urllib.request.Request(_url("/api/chat", base), data=body, headers={"Content-Type": "application/json"})
    try:
        payload = _read_json(req, timeout_s)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise OllamaUnavailable(str(exc)) from exc
    if "error" in payload:
        raise OllamaUnavailable(str(payload["error"]))
    return json.loads(payload["message"]["content"])
