"""Mock OpenAI-compatible backend for tests (stdlib only).

Serves /v1/models and /v1/chat/completions (JSON and SSE streaming).
Optional Bearer ``api_key`` enforcement; every request is recorded.
"""

from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODEL_ID = "mock-model"
REPLY_TEXT = "Resposta simulada."


class MockOpenAI:
    def __init__(self, api_key: str | None = None, model: str = MODEL_ID, reply: str = REPLY_TEXT,
                 chunk_delay: float = 0.0):
        self.api_key = api_key
        self.model = model
        self.reply = reply
        self.chunk_delay = chunk_delay  # seconds between streamed chunks (0 = no pause)
        self.requests: list[dict] = []
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}/v1"

    def start(self, host: str = "127.0.0.1", port: int = 0) -> "MockOpenAI":
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                outer._handle(self, "GET")

            def do_POST(self):
                outer._handle(self, "POST")

        self._server = ThreadingHTTPServer((host, port), Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        return self

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None

    def __enter__(self):
        return self.start()

    def __exit__(self, *exc):
        self.stop()

    def _json(self, h, status, body):
        data = json.dumps(body).encode()
        h.send_response(status)
        h.send_header("Content-Type", "application/json")
        h.send_header("Content-Length", str(len(data)))
        h.end_headers()
        h.wfile.write(data)

    def _handle(self, h: BaseHTTPRequestHandler, method: str):
        body = {}
        if method == "POST":
            raw = h.rfile.read(int(h.headers.get("Content-Length") or 0))
            try:
                body = json.loads(raw or b"{}")
            except ValueError:
                return self._json(h, 400, {"error": {"message": "invalid JSON"}})
        path = h.path.split("?")[0].rstrip("/")
        self.requests.append({"method": method, "path": path, "body": body})
        if self.api_key and h.headers.get("Authorization") != f"Bearer {self.api_key}":
            return self._json(h, 401, {"error": {"message": "invalid api key", "type": "invalid_request_error"}})
        now = int(time.time())
        if path == "/v1/models" and method == "GET":
            return self._json(h, 200, {"object": "list", "data": [
                {"id": self.model, "object": "model", "created": now, "owned_by": "example"}]})
        if path == "/v1/chat/completions" and method == "POST":
            model = body.get("model") or self.model
            if body.get("stream"):
                return self._stream(h, model, now)
            return self._json(h, 200, {
                "id": "chatcmpl-mock", "object": "chat.completion", "created": now, "model": model,
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": self.reply}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            })
        self._json(h, 404, {"error": {"message": "not found"}})

    def _stream(self, h, model, now):
        h.send_response(200)
        h.send_header("Content-Type", "text/event-stream")
        h.send_header("Connection", "close")
        h.end_headers()

        def chunk(delta, finish=None):
            payload = {"id": "chatcmpl-mock", "object": "chat.completion.chunk", "created": now,
                       "model": model, "choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}
            h.wfile.write(f"data: {json.dumps(payload)}\n\n".encode())
            if self.chunk_delay:
                h.wfile.flush()
                time.sleep(self.chunk_delay)

        chunk({"role": "assistant"})
        for word in self.reply.split(" "):
            chunk({"content": word + " "})
        chunk({}, "stop")
        h.wfile.write(b"data: [DONE]\n\n")
        h.wfile.flush()
        h.close_connection = True
