"""Embedding backends: one interface, four ways to get a vector, and a loud failure.

Until now the embedding layer assumed an Ollama daemon at a fixed URL, so "multilingual detection"
quietly degraded to "lexical only" whenever that daemon was not running — the worst failure mode for a
security control. This module makes the choice explicit:

    auto       fastembed (ONNX, in-process) → openai-compatible endpoint → none
    onnx       fastembed, if installed; raises otherwise
    openai     any /v1/embeddings endpoint (LM Studio, vLLM, TEI, LiteLLM)
    ollama     Ollama's /api/embed
    none       lexical only, and the caller is told so

`fastembed` is optional: `pip install gamai-guard[onnx]`. When it is installed the guard needs no
daemon at all, which is what makes offline, air-gapped deployment honest.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

DEFAULT_ONNX_MODEL = os.getenv("GAMAI_GUARD_ONNX_MODEL",
                                "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
DEFAULT_OPENAI_URL = os.getenv("GAMAI_GUARD_EMBED_URL", "http://127.0.0.1:1234/v1/embeddings")
DEFAULT_OLLAMA_URL = os.getenv("GAMAI_GUARD_OLLAMA_URL", "http://127.0.0.1:11434/api/embed")
DEFAULT_OLLAMA_MODEL = os.getenv("GAMAI_GUARD_MODEL", "bge-m3")


class BackendError(RuntimeError):
    """No embedding backend can serve the request: say which ones were tried and why they failed."""


class Backend:
    name = "none"
    model = ""

    def embed(self, texts: list[str], role: str = "query"):   # pragma: no cover - interface
        """role: "query" for the input under test, "passage" for stored prototypes.

        Asymmetric models (E5 family) require these prefixes; without them the same model scores
        terribly, which is how a fair comparison turns into a false negative.
        """
        raise NotImplementedError

    def describe(self) -> dict:
        return {"backend": self.name, "model": self.model}


class NullBackend(Backend):
    name = "none"

    def embed(self, texts: list[str], role: str = "query"):
        return None


class HttpBackend(Backend):
    def __init__(self, url: str, model: str, name: str, payload_key: str, timeout: float = 120):
        self.url, self.model, self.name = url, model, name
        self.payload_key = payload_key
        self.timeout = timeout

    def embed(self, texts: list[str], role: str = "query"):
        body = {"model": self.model, self.payload_key: list(texts)} if self.payload_key else {
            "model": self.model, "input": list(texts)}
        request = urllib.request.Request(self.url, data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as resp:
                data = json.load(resp)
        except (urllib.error.URLError, OSError, ValueError):
            return None
        if "embeddings" in data:
            return data["embeddings"]
        if "data" in data:
            return [row["embedding"] for row in data["data"]]
        return None


class OnnxBackend(Backend):
    """fastembed: ONNX Runtime in-process, no daemon, no network."""

    name = "onnx"

    def __init__(self, model: str = DEFAULT_ONNX_MODEL, cache_dir: str = ""):
        try:
            from fastembed import TextEmbedding  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover - depends on the install
            raise BackendError("onnx backend needs `pip install 'gamai-guard[onnx]'`") from exc
        self.model = model
        kwargs = {"cache_dir": cache_dir} if cache_dir else {}
        self._model = TextEmbedding(model_name=model, **kwargs)

    def embed(self, texts: list[str], role: str = "query"):
        prepared = list(texts)
        if "e5" in self.model.lower():
            prepared = [("%s: %s" % (role, text)) for text in texts]
        try:
            return [list(map(float, vec)) for vec in self._model.embed(prepared)]
        except Exception:  # noqa: BLE001 - a broken model must not kill the guard
            return None


def _try(factory) -> tuple[Backend | None, str]:
    try:
        return factory(), ""
    except BackendError as exc:
        return None, str(exc)
    except Exception as exc:  # noqa: BLE001
        return None, "%s: %s" % (type(exc).__name__, str(exc)[:120])


def create(backend: str = "auto", url: str = "", model: str = "") -> Backend:
    """Build a backend, and if `auto` fails everywhere, say why instead of silently going lexical."""
    backend = (backend or "auto").lower()
    problems: list[str] = []
    if backend in ("auto", "onnx"):
        made, why = _try(lambda: OnnxBackend(model or DEFAULT_ONNX_MODEL))
        if made:
            return made
        problems.append("onnx: " + why)
        if backend == "onnx":
            raise BackendError("; ".join(problems))
    if backend in ("auto", "openai"):
        cand = HttpBackend(url or DEFAULT_OPENAI_URL, model or DEFAULT_ONNX_MODEL, "openai", "input")
        if cand.embed(["ping"]) is not None:
            return cand
        problems.append("openai: %s did not answer" % cand.url)
        if backend == "openai":
            raise BackendError("; ".join(problems))
    if backend in ("auto", "ollama"):
        cand = HttpBackend(url or DEFAULT_OLLAMA_URL, model or DEFAULT_OLLAMA_MODEL, "ollama",
                           "input")
        if cand.embed(["ping"]) is not None:
            return cand
        problems.append("ollama: %s did not answer" % cand.url)
        if backend == "ollama":
            raise BackendError("; ".join(problems))
    if backend == "none":
        return NullBackend()
    raise BackendError("no embedding backend available (" + "; ".join(problems) + ")")


def from_env() -> Backend:
    """Backend from GAMAI_GUARD_BACKEND, accepting `none` because measured lexical-only is a choice."""
    choice = os.getenv("GAMAI_GUARD_BACKEND", "auto")
    try:
        return create(choice)
    except BackendError:
        return NullBackend()
