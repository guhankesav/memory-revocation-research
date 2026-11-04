"""Minimal, auditable LLM access for Phase 6 (and anything else that needs an LLM).

* Exposes the OpenAI-style `client.chat.completions.create(**kwargs)` interface, so MEME's
  own `LLMJudge` and answer prompt can be used unchanged.
* Every call is cached on disk (JSONL keyed by a hash of the full request), so reruns are
  free and reproducible, and every response is logged with token usage.
* Failures are appended to a failures file and RE-RAISED. There is no fallback and no
  synthetic output.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from src.utils.run_metadata import REPO_ROOT


class MissingAPIKeyError(RuntimeError):
    pass


def load_dotenv_if_present() -> None:
    """Load KEY=VALUE lines from the repo's .env into os.environ (without overriding)."""
    p = REPO_ROOT / ".env"
    if not p.exists():
        return
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if v.strip() and k.strip() not in os.environ:
            os.environ[k.strip()] = v.strip()


def require_key(name: str = "OPENAI_API_KEY") -> str:
    load_dotenv_if_present()
    v = os.environ.get(name, "").strip()
    if not v:
        raise MissingAPIKeyError(
            f"{name} is not set. Copy .env.example to .env and set it; no results will be fabricated.")
    return v


def _resp_to_dict(resp: Any) -> dict[str, Any]:
    u = getattr(resp, "usage", None)
    return {
        "content": resp.choices[0].message.content,
        "model": getattr(resp, "model", None),
        "system_fingerprint": getattr(resp, "system_fingerprint", None),
        "usage": {"prompt_tokens": getattr(u, "prompt_tokens", 0) or 0,
                  "completion_tokens": getattr(u, "completion_tokens", 0) or 0},
    }


def _dict_to_resp(d: dict[str, Any]) -> SimpleNamespace:
    return SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=d["content"]))],
        usage=SimpleNamespace(**d["usage"]), model=d.get("model"),
        system_fingerprint=d.get("system_fingerprint"))


class CachedChatClient:
    """Caching proxy around an OpenAI-compatible client (or any object with the same API)."""

    def __init__(self, inner: Any, cache_path: Path, failures_path: Path, tag: str = "") -> None:
        self._inner = inner
        self.cache_path = cache_path
        self.failures_path = failures_path
        self.tag = tag
        self._lock = threading.Lock()
        self._cache: dict[str, dict[str, Any]] = {}
        self.stats = {"calls": 0, "cache_hits": 0, "prompt_tokens": 0, "completion_tokens": 0,
                      "by_model": {}}
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        if cache_path.exists():
            for line in cache_path.read_text().splitlines():
                if line.strip():
                    rec = json.loads(line)
                    self._cache[rec["key"]] = rec["response"]
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    @staticmethod
    def request_key(kwargs: dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(kwargs, sort_keys=True).encode()).hexdigest()

    def _account(self, model: str, d: dict[str, Any], hit: bool) -> None:
        with self._lock:
            self.stats["cache_hits" if hit else "calls"] += 1
            if not hit:
                self.stats["prompt_tokens"] += d["usage"]["prompt_tokens"]
                self.stats["completion_tokens"] += d["usage"]["completion_tokens"]
                m = self.stats["by_model"].setdefault(model, {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0})
                m["calls"] += 1
                m["prompt_tokens"] += d["usage"]["prompt_tokens"]
                m["completion_tokens"] += d["usage"]["completion_tokens"]

    def _create(self, **kwargs: Any) -> SimpleNamespace:
        key = self.request_key(kwargs)
        with self._lock:
            cached = self._cache.get(key)
        if cached is not None:
            self._account(kwargs.get("model", "?"), cached, hit=True)
            return _dict_to_resp(cached)
        t0 = time.time()
        try:
            resp = self._inner.chat.completions.create(**kwargs)
        except Exception as e:  # record, then re-raise: never fabricate
            with self._lock, open(self.failures_path, "a") as f:
                f.write(json.dumps({"ts": time.time(), "tag": self.tag, "key": key, "model": kwargs.get("model"),
                                    "error_type": type(e).__name__, "error": str(e)[:2000]}) + "\n")
            raise
        d = _resp_to_dict(resp)
        d["latency_sec"] = round(time.time() - t0, 3)
        with self._lock:
            self._cache[key] = d
            with open(self.cache_path, "a") as f:
                f.write(json.dumps({"key": key, "request": kwargs, "response": d}) + "\n")
        self._account(kwargs.get("model", "?"), d, hit=False)
        return _dict_to_resp(d)


def openai_client(cache_path: Path, failures_path: Path, tag: str = "") -> CachedChatClient:
    key = require_key("OPENAI_API_KEY")
    from openai import OpenAI
    return CachedChatClient(OpenAI(api_key=key), cache_path, failures_path, tag)


def estimate_cost(by_model: dict[str, dict[str, int]], prices: dict[str, dict[str, float]]) -> dict[str, Any]:
    """USD estimate from a price table in USD per 1M tokens (config-provided, NOT authoritative)."""
    total = 0.0
    per: dict[str, Any] = {}
    for m, u in by_model.items():
        p = prices.get(m)
        if p is None:
            per[m] = None
            continue
        c = u["prompt_tokens"] / 1e6 * p["input"] + u["completion_tokens"] / 1e6 * p["output"]
        per[m] = round(c, 4)
        total += c
    return {"usd_estimate_total": round(total, 4), "per_model": per,
            "note": "Estimate from config price table; verify against the provider's billing dashboard."}
