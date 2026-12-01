#!/usr/bin/env python3
"""Local server for the SQL Optimizer Agent. Uses only the Python standard library.

It serves the page in ./app and exposes POST /api/complete, which forwards a prompt
to the Anthropic API using the key in the ANTHROPIC_API_KEY environment variable
(or in a .env file next to this script).
"""
import json
import os
import sys
import threading
import urllib.error
import urllib.request
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP = ROOT / "app"
API_URL = "https://api.anthropic.com/v1/messages"
MAX_BODY = 25 * 1024 * 1024


def load_env():
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env()


def model():
    return os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")


def max_tokens():
    try:
        return int(os.environ.get("ANTHROPIC_MAX_TOKENS", "16000"))
    except ValueError:
        return 16000


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):
        if "/api/" in (args[0] if args else ""):
            sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def _json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/health":
            return self._json(200, {"ok": True, "api_key": bool(os.environ.get("ANTHROPIC_API_KEY")), "model": model()})
        return super().do_GET()

    def do_POST(self):
        if self.path.split("?")[0] != "/api/complete":
            return self._json(404, {"code": "not_found", "error": "Unknown endpoint"})
        key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
        if not key:
            return self._json(400, {"code": "no_api_key", "error": "ANTHROPIC_API_KEY is not set. Add it to the .env file and restart server.py."})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BODY:
                return self._json(413, {"code": "bad_request", "error": "Request is empty or too large."})
            data = json.loads(self.rfile.read(length))
            messages = data.get("messages")
            if not isinstance(messages, list) or not messages:
                raise ValueError("messages must be a non-empty list")
        except (ValueError, json.JSONDecodeError) as exc:
            return self._json(400, {"code": "bad_request", "error": str(exc)})

        payload = json.dumps({"model": model(), "max_tokens": max_tokens(), "messages": messages}).encode("utf-8")
        req = urllib.request.Request(API_URL, data=payload, method="POST", headers={
            "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as resp:
                result = json.loads(resp.read())
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            try:
                detail = json.loads(detail)["error"]["message"]
            except Exception:
                pass
            code = {401: "invalid_api_key", 429: "rate_limited"}.get(exc.code, "api_error")
            return self._json(502, {"code": code, "error": "Anthropic API error %s: %s" % (exc.code, detail)})
        except (urllib.error.URLError, TimeoutError) as exc:
            return self._json(502, {"code": "network_error", "error": "Could not reach the Anthropic API: %s" % exc})

        text = "".join(b.get("text", "") for b in result.get("content", []) if b.get("type") == "text")
        return self._json(200, {"text": text, "truncated": result.get("stop_reason") == "max_tokens"})


def main():
    port = int(os.environ.get("PORT", sys.argv[1] if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8000))
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)  # localhost only
    url = "http://127.0.0.1:%d" % port
    print("SQL Optimizer Agent running at %s  (Ctrl+C to stop)" % url)
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("Note: ANTHROPIC_API_KEY is not set. Add it to .env (see README) before optimizing.")
    if "--no-browser" not in sys.argv:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
