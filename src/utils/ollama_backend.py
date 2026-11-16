"""Open-source local model backend (Ollama HTTP API). Label: EXPLORATORY_OSS_BACKEND.

* Deterministic settings by default: temperature 0, fixed seed, fixed num_ctx / num_predict.
* Every call cached on disk; key = sha256(backend, model, model digest, options, prompt).
  Identical prompts are never sent twice. Cache file is append-only.
* The model digest (Ollama manifest id) is recorded so results can be tied to exact weights.
* Failures are recorded and returned as ok=False, never replaced with synthetic text.
* Also provides `embed()` for open-source embedding models (e.g. nomic-embed-text), cached likewise.

Results produced with this backend are exploratory open-weight-model results. They are NOT official MEME results.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

from src.utils.llm_backends import Completion, LLMBackend

OSS_LABEL = "EXPLORATORY_OSS_BACKEND"


def _post(url: str, payload: dict[str, Any], timeout: int) -> dict[str, Any]:
    req = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def ollama_model_info(model: str, host: str = "http://localhost:11434") -> dict[str, Any]:
    tags = json.loads(urllib.request.urlopen(f"{host}/api/tags", timeout=30).read())
    m = next((t for t in tags.get("models", []) if model in (t["name"], t["model"], t["name"].removesuffix(":latest"))), None)
    if m is None:
        raise RuntimeError(f"Ollama model {model!r} not installed")
    show = _post(f"{host}/api/show", {"model": model}, 60)
    d = show.get("details", {})
    return {"model": model, "digest": m.get("digest"), "size_bytes": m.get("size"),
            "family": d.get("family"), "parameter_size": d.get("parameter_size"),
            "quantization": d.get("quantization_level"), "format": d.get("format"),
            "context_length": next((v for k, v in show.get("model_info", {}).items() if k.endswith("context_length")), None)}


class OllamaBackend(LLMBackend):
    name = "ollama"
    result_label = OSS_LABEL

    def __init__(self, cache_path: Path, model: str, options: dict[str, Any], host: str = "http://localhost:11434",
                 timeout_sec: int = 600, max_attempts: int = 2) -> None:
        self.model, self.options, self.host = model, dict(options), host
        self.timeout, self.max_attempts = timeout_sec, max_attempts
        self.info = ollama_model_info(model, host)
        self.digest = self.info["digest"]
        self.cache_path = cache_path
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._cache: dict[str, dict[str, Any]] = {}
        if cache_path.exists():
            for line in cache_path.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    self._cache[r["key"]] = r
        self.usage: dict[str, dict[str, float]] = {}
        self.failures: list[dict[str, Any]] = []

    def cache_key(self, prompt: str, options: dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps({"backend": self.name, "model": self.model, "digest": self.digest,
                                          "options": options, "prompt": prompt}, sort_keys=True).encode()).hexdigest()

    def _acct(self, role: str, **inc: float) -> None:
        with self._lock:
            d = self.usage.setdefault(role, {"calls": 0, "cache_hits": 0, "failed_attempts": 0, "prompt_tokens": 0,
                                             "output_tokens": 0, "runtime_sec": 0.0})
            for k, v in inc.items():
                d[k] += v

    def complete(self, prompt: str, *, role: str, num_predict: int | None = None) -> Completion:
        opts = dict(self.options)
        if num_predict is not None:
            opts["num_predict"] = num_predict
        key = self.cache_key(prompt, opts)
        with self._lock:
            hit = self._cache.get(key)
        if hit is not None:
            self._acct(role, cache_hits=1)
            return Completion(hit["text"], True, None, {"cached": True, "key": key, **hit.get("meta", {})})
        err = None
        for attempt in range(1, self.max_attempts + 1):
            t0 = time.time()
            try:
                d = _post(f"{self.host}/api/generate",
                          {"model": self.model, "prompt": prompt, "stream": False, "options": opts}, self.timeout)
                text = (d.get("response") or "").strip()
                rt = round(time.time() - t0, 3)
                meta = {"prompt_eval_count": d.get("prompt_eval_count"), "eval_count": d.get("eval_count"),
                        "done_reason": d.get("done_reason"), "runtime_sec": rt, "attempt": attempt}
                self._acct(role, calls=1, runtime_sec=rt, prompt_tokens=d.get("prompt_eval_count") or 0,
                           output_tokens=d.get("eval_count") or 0)
                entry = {"key": key, "role": role, "model": self.model, "digest": self.digest, "options": opts,
                         "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "text": text, "meta": meta}
                with self._lock:
                    self._cache[key] = entry
                    with open(self.cache_path, "a") as f:
                        f.write(json.dumps(entry) + "\n")
                return Completion(text, True, None, {"cached": False, "key": key, **meta})
            except Exception as e:  # noqa: BLE001 - record any transport failure
                err = f"{type(e).__name__}: {e}"
                self._acct(role, failed_attempts=1)
                time.sleep(2 * attempt)
        with self._lock:
            self.failures.append({"key": key, "role": role, "error": err})
        return Completion(None, False, err, {"key": key})

    def describe(self) -> dict[str, Any]:
        return {"backend": self.name, "result_label": self.result_label, "runtime": "ollama", "host": self.host,
                **self.info, "options": self.options,
                "api": "/api/generate (model default chat template, no custom system prompt)"}


class OllamaEmbedder:
    """Open-source embeddings through Ollama /api/embed, cached to disk (one JSON line per text)."""

    def __init__(self, cache_path: Path, model: str = "nomic-embed-text", host: str = "http://localhost:11434") -> None:
        self.model, self.host = model, host
        self.info = ollama_model_info(model, host)
        self.cache_path = cache_path
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        self._cache: dict[str, list[float]] = {}
        if cache_path.exists():
            for line in cache_path.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    self._cache[r["key"]] = r["vec"]
        self.calls = 0

    def key(self, text: str) -> str:
        return hashlib.sha256(json.dumps([self.model, self.info["digest"], text]).encode()).hexdigest()

    def embed(self, texts: list[str]) -> list[list[float]]:
        missing = list(dict.fromkeys(t for t in texts if self.key(t) not in self._cache))
        for i in range(0, len(missing), 32):
            batch = missing[i:i + 32]
            d = _post(f"{self.host}/api/embed", {"model": self.model, "input": batch}, 300)
            self.calls += 1
            with open(self.cache_path, "a") as f:
                for t, v in zip(batch, d["embeddings"]):
                    k = self.key(t)
                    self._cache[k] = v
                    f.write(json.dumps({"key": k, "vec": [round(x, 6) for x in v]}) + "\n")
        return [self._cache[self.key(t)] for t in texts]
