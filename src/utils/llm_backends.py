"""LLM backend abstraction.

* `LLMBackend`        — interface: complete(prompt, role) -> Completion
* `OpenAIAPIBackend`  — thin adapter over the EXISTING, unchanged `src.utils.llm.CachedChatClient`
                        (official pipeline; key from .env only).
* `CodexCLIBackend`   — EXPERIMENTAL: local Codex CLI (`codex exec`) signed in with a ChatGPT account.
                        Every result produced with it is labelled EXPLORATORY_CODEX_BACKEND and must never
                        be presented as an official MEME reproduction or as gpt-4.1-mini / gpt-4o / OpenAI
                        API results.

Codex calls are pure model inference, not coding-agent tasks:
  * `--sandbox read-only` (no writes), `--ephemeral` (no session files), `--skip-git-repo-check`,
    `-C <empty scratch dir>` (project not in the working directory), `--ignore-user-config`
    (the user's ~/.codex/config.toml pins a model unsupported for ChatGPT accounts), stdin closed.
  * Structured output only: `--json` JSONL events (+ `-o` last message). Terminal text is never parsed.
  * A prompt prefix asks for text only. Any tool/command/file event in the stream marks the call
    INVALID (contamination guard: a read-only sandbox can still READ files) and it is retried once.
  * The scratch dir must still be empty after every call; otherwise the run aborts.
  * Every attempt (stdout events, stderr, exit code, runtime, usage) is logged; failures are recorded,
    never replaced by synthetic text.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

EXPLORATORY_LABEL = "EXPLORATORY_CODEX_BACKEND"
TEXT_ONLY_PREFIX = ("Use no tools: do not run commands, do not read or write files, do not browse. "
                    "Reply with only the requested final text.\n\n")
NON_TOOL_ITEM_TYPES = {"agent_message", "reasoning", "error"}   # "error" items are warnings (e.g. metadata)


@dataclass
class Completion:
    text: str | None
    ok: bool
    error: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)


class LLMBackend(ABC):
    name: str = "abstract"
    result_label: str = ""

    @abstractmethod
    def complete(self, prompt: str, *, role: str) -> Completion: ...

    @abstractmethod
    def describe(self) -> dict[str, Any]: ...


class OpenAIAPIBackend(LLMBackend):
    """Adapter over the unchanged official client (src.utils.llm.CachedChatClient)."""

    name = "openai_api"
    result_label = "OPENAI_API"

    def __init__(self, client: Any, model: str, temperature: float = 0, max_tokens: int = 500,
                 seed: int | None = None) -> None:
        self.client, self.model, self.temperature, self.max_tokens, self.seed = client, model, temperature, max_tokens, seed

    def complete(self, prompt: str, *, role: str) -> Completion:
        kw: dict[str, Any] = {"model": self.model, "temperature": self.temperature, "max_tokens": self.max_tokens,
                              "messages": [{"role": "user", "content": prompt}]}
        if self.seed is not None:
            kw["seed"] = self.seed
        r = self.client.with_role(role).chat.completions.create(**kw)
        return Completion(r.choices[0].message.content.strip(), True, None, {"model": getattr(r, "model", None)})

    def describe(self) -> dict[str, Any]:
        return {"backend": self.name, "model": self.model, "temperature": self.temperature, "seed": self.seed}


def parse_codex_events(stdout: str) -> dict[str, Any]:
    """Parse `codex exec --json` JSONL. Returns final text, usage, errors, tool events, warnings."""
    texts, errors, warnings, tools, events = [], [], [], [], []
    usage: dict[str, Any] = {}
    thread_id = None
    for line in stdout.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            errors.append(f"non-JSON line on stdout: {line[:200]}")
            continue
        t = e.get("type")
        events.append(t)
        if t == "thread.started":
            thread_id = e.get("thread_id")
        elif t in ("item.completed", "item.started", "item.updated"):
            item = e.get("item", {})
            it = item.get("type")
            if it == "agent_message" and t == "item.completed":
                texts.append(item.get("text", ""))
            elif it == "error":
                warnings.append(item.get("message", ""))
            elif it not in NON_TOOL_ITEM_TYPES:
                tools.append({"event": t, "item_type": it, "item": json.dumps(item)[:500]})
        elif t == "turn.completed":
            usage = e.get("usage", {}) or {}
        elif t == "error":
            errors.append(e.get("message", ""))
        elif t == "turn.failed":
            errors.append((e.get("error") or {}).get("message", "turn.failed"))
    return {"text": texts[-1] if texts else None, "usage": usage, "errors": errors, "warnings": warnings,
            "tool_events": tools, "event_types": events, "thread_id": thread_id}


class CodexCLIBackend(LLMBackend):
    name = "codex_cli"
    result_label = EXPLORATORY_LABEL

    def __init__(self, out_dir: Path, codex_path: str = "codex", model: str | None = None,
                 timeout_sec: int = 300, max_attempts: int = 2, ignore_user_config: bool = True,
                 prefix: str = TEXT_ONLY_PREFIX) -> None:
        resolved = shutil.which(codex_path)
        if not resolved:
            raise RuntimeError(f"Codex CLI not found: {codex_path!r}")
        self.codex = resolved
        self.model = model
        self.timeout = timeout_sec
        self.max_attempts = max_attempts
        self.ignore_user_config = ignore_user_config
        self.prefix = prefix
        self.version = subprocess.run([resolved, "--version"], capture_output=True, text=True,
                                      stdin=subprocess.DEVNULL).stdout.strip()
        self.out_dir = out_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        self.workdir = Path(tempfile.mkdtemp(prefix="codex_infer_empty_"))
        self.calls_log = out_dir / "codex_calls.jsonl"
        self.cache_path = out_dir / "codex_cache.jsonl"
        self._lock = threading.Lock()
        self._cache: dict[str, dict[str, Any]] = {}
        if self.cache_path.exists():
            for line in self.cache_path.read_text().splitlines():
                if line.strip():
                    r = json.loads(line)
                    self._cache[r["key"]] = r
        self.usage: dict[str, dict[str, float]] = {}

    # ------------------------------------------------------------------ helpers
    def command(self, prompt: str, last_msg_file: Path) -> list[str]:
        cmd = [self.codex, "exec"]
        if self.ignore_user_config:
            cmd.append("--ignore-user-config")
        cmd += ["--sandbox", "read-only", "--skip-git-repo-check", "--ephemeral", "-C", str(self.workdir),
                "--json", "-o", str(last_msg_file)]
        if self.model:
            cmd += ["-m", self.model]
        return cmd + [self.prefix + prompt]

    def cache_key(self, prompt: str) -> str:
        return hashlib.sha256(json.dumps({"backend": self.name, "version": self.version, "model": self.model,
                                          "ignore_user_config": self.ignore_user_config, "prefix": self.prefix,
                                          "prompt": prompt}, sort_keys=True).encode()).hexdigest()

    def _acct(self, role: str, **inc: float) -> None:
        with self._lock:
            d = self.usage.setdefault(role, {"calls": 0, "cache_hits": 0, "failed_attempts": 0,
                                             "tool_event_attempts": 0, "input_tokens": 0, "cached_input_tokens": 0,
                                             "output_tokens": 0, "reasoning_output_tokens": 0, "runtime_sec": 0.0})
            for k, v in inc.items():
                d[k] += v

    def _check_workdir(self) -> None:
        leftovers = [p.name for p in self.workdir.iterdir()]
        if leftovers:
            raise RuntimeError(f"Codex created files in the inference workdir {self.workdir}: {leftovers}. Aborting.")

    # ------------------------------------------------------------------ main entry
    def complete(self, prompt: str, *, role: str) -> Completion:
        key = self.cache_key(prompt)
        with self._lock:
            hit = self._cache.get(key)
        if hit is not None:
            self._acct(role, cache_hits=1)
            return Completion(hit["text"], True, None, {"cached": True, "key": key, **hit.get("meta", {})})
        last_err = None
        for attempt in range(1, self.max_attempts + 1):
            with tempfile.TemporaryDirectory(prefix="codex_out_") as td:
                lm = Path(td) / "last.txt"
                t0 = time.time()
                try:
                    p = subprocess.run(self.command(prompt, lm), capture_output=True, text=True,
                                       stdin=subprocess.DEVNULL, timeout=self.timeout)
                    rc, out, err = p.returncode, p.stdout, p.stderr
                except subprocess.TimeoutExpired as e:
                    rc, out, err = -999, (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "TIMEOUT"
                rt = round(time.time() - t0, 3)
                last_file = lm.read_text() if lm.exists() else None
            self._check_workdir()
            parsed = parse_codex_events(out)
            u = parsed["usage"]
            ok = rc == 0 and parsed["text"] is not None and not parsed["errors"] and not parsed["tool_events"]
            err_msg = None
            if not ok:
                err_msg = ("tool_use_detected" if parsed["tool_events"] else
                           "; ".join(parsed["errors"]) or f"exit={rc} no agent_message")
            rec = {"ts": time.time(), "key": key, "role": role, "attempt": attempt, "exit_code": rc,
                   "runtime_sec": rt, "ok": ok, "error": err_msg, "thread_id": parsed["thread_id"],
                   "usage": u, "warnings": parsed["warnings"], "tool_events": parsed["tool_events"],
                   "event_types": parsed["event_types"], "stdout_jsonl": out, "stderr": err[-4000:],
                   "last_message_file": last_file, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()}
            with self._lock, open(self.calls_log, "a") as f:
                f.write(json.dumps(rec) + "\n")
            self._acct(role, calls=1, runtime_sec=rt, input_tokens=u.get("input_tokens", 0) or 0,
                       cached_input_tokens=u.get("cached_input_tokens", 0) or 0,
                       output_tokens=u.get("output_tokens", 0) or 0,
                       reasoning_output_tokens=u.get("reasoning_output_tokens", 0) or 0,
                       failed_attempts=0 if ok else 1, tool_event_attempts=1 if parsed["tool_events"] else 0)
            if ok:
                text = parsed["text"].strip()
                meta = {"thread_id": parsed["thread_id"], "usage": u, "attempt": attempt, "runtime_sec": rt,
                        "model_reported": None}
                with self._lock:
                    entry = {"key": key, "role": role, "text": text, "meta": meta}
                    self._cache[key] = entry
                    with open(self.cache_path, "a") as f:
                        f.write(json.dumps(entry) + "\n")
                return Completion(text, True, None, {"cached": False, "key": key, **meta})
            last_err = err_msg
            if attempt < self.max_attempts:
                time.sleep(5 * attempt)
        return Completion(None, False, last_err, {"key": key})

    def describe(self) -> dict[str, Any]:
        return {"backend": self.name, "result_label": self.result_label, "codex_version": self.version,
                "codex_path": self.codex,
                "model": self.model or "Codex built-in default under --ignore-user-config (model name NOT exposed "
                                       "in `codex exec --json` events)",
                "sandbox": "read-only", "ephemeral": True, "ignore_user_config": self.ignore_user_config,
                "workdir": "fresh empty temp dir (verified empty after every call)",
                "structured_output": "codex exec --json (JSONL events) + -o last message",
                "text_only_prefix": self.prefix, "max_attempts": self.max_attempts, "timeout_sec": self.timeout,
                "temperature": "not configurable via codex exec (not set)",
                "seed": "not supported by codex exec"}

    def close(self) -> None:
        shutil.rmtree(self.workdir, ignore_errors=True)
