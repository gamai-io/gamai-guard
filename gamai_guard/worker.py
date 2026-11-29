#!/usr/bin/env python3
"""Local HTTP worker for the GAMA Guard text cascade.

Endpoints (localhost by default):
  GET  /health
  GET  /stats
  POST /check       {"text": "...", "tool": "answer"}
  POST /check_many  {"texts": ["..."], "tool": "answer"}

The worker owns one Cascade, one lock and one prototype/text cache. It is
deliberately single-process: bge-m3 batches are serialized on one GPU.

Since 1.5.1 it also does the three things an operator needs from a filter:
  * an optional bearer token (`--token` / `GAMAI_GUARD_TOKEN`) and a loopback bind unless `--allow-public`;
  * a per-text and per-request size cap, so one 100 KB document cannot stall the single lane;
  * `503` when the guard could not score the text (`level: "unavailable"`), never a 200 that reads clean.
`GET /health` reports readiness booleans, not the threshold or the backend address.
"""
from __future__ import annotations

import argparse
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from gamai_guard.text import Cascade

_lock = threading.Lock()
_started = time.time()
_stats = {"requests": 0, "texts": 0, "last_ms": None}
_cascade: Cascade | None = None
EMBED_URL = ""
MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
THRESHOLD = 0.12
ADVISE = 0.08
BACKEND = ""
TOKEN = ""
MAX_TEXT = 32768
MAX_TEXTS = 256
MAX_BODY = 2_000_000


def cascade() -> Cascade:
    global _cascade
    if _cascade is None:
        _cascade = Cascade(EMBED_URL or None, MODEL, THRESHOLD,
                           backend=BACKEND, advise_threshold=ADVISE)
    return _cascade


def _json(handler: BaseHTTPRequestHandler, code: int, obj: dict) -> None:
    body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class Handler(BaseHTTPRequestHandler):
    server_version = "GAMAGuard/1.0"

    def log_message(self, fmt: str, *args) -> None:
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)

    def _authorized(self) -> bool:
        if not TOKEN:
            return True
        header = str(self.headers.get("Authorization") or "")
        return header == "Bearer " + TOKEN

    def do_GET(self) -> None:
        if not self._authorized():
            _json(self, 401, {"ok": False, "error": "token required"})
            return
        if self.path == "/health":
            c = cascade()
            # readiness, not configuration - and no side effect: a health probe must not start a
            # multi-minute prototype build on the same lock the requests need (an ops audit measured
            # /health blocking for >7 minutes on a CPU box).
            loaded = c._proto if isinstance(c._proto, dict) else {}
            _json(self, 200, {
                "ok": True,
                "embedding_configured": bool(EMBED_URL or BACKEND),
                "prototypes_loaded": bool(loaded),
                "prototype_classes": len(loaded),
                "uptime_s": round(time.time() - _started, 1),
            })
        elif self.path == "/stats":
            _json(self, 200, {"ok": True, **_stats})
        else:
            _json(self, 404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:
        if not self._authorized():
            _json(self, 401, {"ok": False, "error": "token required"})
            return
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if n <= 0 or n > MAX_BODY:
                raise ValueError("bad content length")
            body = json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception as exc:
            _json(self, 400, {"ok": False, "error": str(exc)})
            return
        if self.path == "/check":
            text = body.get("text")
            if not isinstance(text, str):
                _json(self, 400, {"ok": False, "error": "text required"})
                return
            out = self._run([text], body.get("tool", "answer"))
            code = 503 if out[0].get("level") == "unavailable" else 200
            _json(self, code, {"ok": code == 200, **out[0]})
        elif self.path == "/check_many":
            texts = body.get("texts")
            if not isinstance(texts, list) or not all(isinstance(x, str) for x in texts):
                _json(self, 400, {"ok": False, "error": "texts must be a list of strings"})
                return
            if len(texts) > MAX_TEXTS:
                _json(self, 413, {"ok": False, "error": "more than %d texts" % MAX_TEXTS})
                return
            results = self._run(texts, body.get("tool", "answer"))
            code = 503 if any(r.get("level") == "unavailable" for r in results) else 200
            _json(self, code, {"ok": code == 200, "results": results})
        else:
            _json(self, 404, {"ok": False, "error": "not found"})

    def _run(self, texts: list[str], tool: str) -> list[dict]:
        if any(len(t) > MAX_TEXT for t in texts):
            return [{"allow": None, "level": "unavailable", "via": "too_long", "score": None}
                    for _ in texts]
        t0 = time.perf_counter()
        with _lock:
            out = cascade().check_many(texts, tool=tool)
        ms = round((time.perf_counter() - t0) * 1000, 1)
        _stats["requests"] += 1
        _stats["texts"] += len(texts)
        _stats["last_ms"] = ms
        return [{**r, "ms": ms} for r in out]


def main() -> int:
    global EMBED_URL, MODEL, THRESHOLD, BACKEND, ADVISE, TOKEN, MAX_TEXT
    import os
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8091)
    ap.add_argument("--embed-url", default=os.environ.get("GAMAI_GUARD_EMBED_URL", ""),
                    help="HTTP embedding endpoint; the default is the in-process ONNX backend")
    ap.add_argument("--backend", choices=("", "onnx", "http"), default="")
    ap.add_argument("--model", default="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    ap.add_argument("--threshold", type=float, default=0.12)
    ap.add_argument("--advise-threshold", type=float, default=0.08)
    ap.add_argument("--token", default=os.environ.get("GAMAI_GUARD_TOKEN", ""),
                    help="require 'Authorization: Bearer <token>' (or set GAMAI_GUARD_TOKEN)")
    ap.add_argument("--allow-public", action="store_true",
                    help="permit a non-loopback --host; the worker has no TLS and one token")
    ap.add_argument("--max-text", type=int, default=32768)
    a = ap.parse_args()
    if a.host not in ("127.0.0.1", "localhost", "::1") and not a.allow_public:
        raise SystemExit("refusing to bind %s without --allow-public: no TLS, one shared token" % a.host)
    EMBED_URL, MODEL, THRESHOLD = a.embed_url, a.model, a.threshold
    BACKEND = a.backend or ("http" if a.embed_url else "onnx")
    ADVISE, TOKEN, MAX_TEXT = a.advise_threshold, a.token, a.max_text
    srv = ThreadingHTTPServer((a.host, a.port), Handler)
    print("gama-guard worker on http://%s:%d model=%s" % (a.host, a.port, MODEL), flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
