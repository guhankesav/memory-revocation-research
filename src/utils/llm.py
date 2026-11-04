"""Minimal, auditable LLM access.

Key handling (strict):
  * OPENAI_API_KEY is read ONLY from the repository's local `.env` file. Shell environment
    variables and command-line arguments are deliberately ignored.
  * The key is never printed, logged, cached, or written to any result file.
    `redact()` scrubs it from any text captured from subprocesses.
  * A missing key raises MissingAPIKeyError; callers record status BLOCKED_NO_API_KEY.

Client behaviour:
  * Exposes the OpenAI-style `client.chat.completions.create(**kwargs)` interface, so MEME's
    own LLMJudge and answer prompt can be used unchanged.
  * Every call is cached on disk (JSONL keyed by a hash of the full request; the key is not
    part of the request), so reruns are free and reproducible.
  * Usage (calls, input/output tokens) is counted per role (summarize / answer / judge /
    semantic_capture / api_check). No dollar estimates are computed anywhere.
  * Failures are appended to a failures file and RE-RAISED. No fallback, no synthetic output.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from src.utils.run_metadata import REPO_ROOT

BLOCKED_STATUS = "BLOCKED_NO_API_KEY"


class MissingAPIKeyError(RuntimeError):
    pass


def read_key_from_dotenv(name: str = "OPENAI_API_KEY", dotenv: Path | None = None) -> str:
    """Return the key from `.env` only. Raises MissingAPIKeyError if absent or empty."""
    p = dotenv or (REPO_ROOT / ".env")
    if not p.is_file():
        raise MissingAPIKeyError(f"{BLOCKED_STATUS}: {p.name} not found in the repository root. "
                                 "Create it from .env.example and set OPENAI_API_KEY.")
    for line in p.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() == name:
            v = v.strip().strip('"').strip("'")
            if v:
                return v
    raise MissingAPIKeyError(f"{BLOCKED_STATUS}: {name} is missing or empty in .env.")


def redact(text: str, secret: str | None) -> str:
    if not secret or not text:
        return text
    return text.replace(secret, "[REDACTED]")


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


def _empty_counts() -> dict[str, int]:
    return {"calls": 0, "cache_hits": 0, "input_tokens": 0, "output_tokens": 0}


class CachedChatClient:
    """Caching, usage-counting proxy around an OpenAI-compatible client.

    `role` labels usage; `with_role(r)` returns a view sharing the same cache and counters.
    """

    def __init__(self, inner: Any, cache_path: Path, failures_path: Path, role: str = "default",
                 _shared: dict[str, Any] | None = None) -> None:
        self._inner = inner
        self.role = role
        if _shared is None:
            cache_path.parent.mkdir(parents=True, exist_ok=True)
            _shared = {"lock": threading.Lock(), "cache": {}, "usage": {}, "cache_path": cache_path,
                       "failures_path": failures_path}
            if cache_path.exists():
                for line in cache_path.read_text().splitlines():
                    if line.strip():
                        rec = json.loads(line)
                        _shared["cache"][rec["key"]] = rec["response"]
        self._s = _shared
        self.cache_path = _shared["cache_path"]
        self.failures_path = _shared["failures_path"]
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def with_role(self, role: str) -> "CachedChatClient":
        return CachedChatClient(self._inner, self.cache_path, self.failures_path, role, self._s)

    @property
    def usage(self) -> dict[str, Any]:
        """{role: {model: {calls, cache_hits, input_tokens, output_tokens}}} (deep copy)."""
        with self._s["lock"]:
            return json.loads(json.dumps(self._s["usage"]))

    @staticmethod
    def request_key(kwargs: dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(kwargs, sort_keys=True).encode()).hexdigest()

    def _account(self, model: str, d: dict[str, Any], hit: bool) -> None:
        with self._s["lock"]:
            c = self._s["usage"].setdefault(self.role, {}).setdefault(model, _empty_counts())
            if hit:
                c["cache_hits"] += 1
            else:
                c["calls"] += 1
                c["input_tokens"] += d["usage"]["prompt_tokens"]
                c["output_tokens"] += d["usage"]["completion_tokens"]

    def _create(self, **kwargs: Any) -> SimpleNamespace:
        key = self.request_key(kwargs)
        with self._s["lock"]:
            cached = self._s["cache"].get(key)
        if cached is not None:
            self._account(kwargs.get("model", "?"), cached, hit=True)
            return _dict_to_resp(cached)
        t0 = time.time()
        try:
            resp = self._inner.chat.completions.create(**kwargs)
        except Exception as e:  # record, then re-raise: never fabricate
            with self._s["lock"], open(self.failures_path, "a") as f:
                f.write(json.dumps({"ts": time.time(), "role": self.role, "key": key,
                                    "model": kwargs.get("model"), "error_type": type(e).__name__,
                                    "error": str(e)[:2000]}) + "\n")
            raise
        d = _resp_to_dict(resp)
        d["latency_sec"] = round(time.time() - t0, 3)
        with self._s["lock"]:
            self._s["cache"][key] = d
            with open(self.cache_path, "a") as f:
                f.write(json.dumps({"key": key, "role": self.role, "request": kwargs, "response": d}) + "\n")
        self._account(kwargs.get("model", "?"), d, hit=False)
        return _dict_to_resp(d)


def openai_client(cache_path: Path, failures_path: Path, role: str = "default") -> CachedChatClient:
    """Real OpenAI client; key strictly from .env (raises MissingAPIKeyError otherwise)."""
    key = read_key_from_dotenv("OPENAI_API_KEY")
    from openai import OpenAI
    return CachedChatClient(OpenAI(api_key=key), cache_path, failures_path, role)


def usage_totals(usage: dict[str, Any]) -> dict[str, Any]:
    """Collapse {role: {model: counts}} into per-role and overall call/token totals."""
    per_role = {}
    tot = _empty_counts()
    for role, models in usage.items():
        r = _empty_counts()
        for c in models.values():
            for k in r:
                r[k] += c[k]
        per_role[role] = r
        for k in tot:
            tot[k] += r[k]
    return {"per_role": per_role, "total": tot, "by_role_and_model": usage,
            "note": "Token/call counts only. No dollar estimate is computed; apply current provider pricing separately."}
