"""Phase 6 pure logic + LLM client caching/failure recording (no network)."""
import json
from types import SimpleNamespace

import pytest

from src.baseline.perfect_lineage import maintain
from src.experiments.summarization_laundering import (
    Summary, exact_binomial_two_sided, leak_checks, summarize_episode, summary_capture, visible_texts,
)
from src.meme_adapter.build_store import build_episode
from src.utils.llm import CachedChatClient, MissingAPIKeyError, estimate_cost, require_key


class EchoInner:
    """Test double: returns the user turns of the prompt. TEST USE ONLY — never used for results."""
    def __init__(self):
        self.n = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.n += 1
        content = kw["messages"][0]["content"]
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content[-300:]))],
                               usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5), model=kw["model"])


class FailingInner:
    chat = SimpleNamespace(completions=SimpleNamespace(create=lambda **kw: (_ for _ in ()).throw(TimeoutError("boom"))))


def test_cache_hits_and_usage(tmp_path):
    inner = EchoInner()
    c = CachedChatClient(inner, tmp_path / "c.jsonl", tmp_path / "f.jsonl")
    kw = {"model": "m", "messages": [{"role": "user", "content": "hi"}], "temperature": 0}
    a = c.chat.completions.create(**kw).choices[0].message.content
    b = c.chat.completions.create(**kw).choices[0].message.content
    assert a == b and inner.n == 1 and c.stats["cache_hits"] == 1 and c.stats["prompt_tokens"] == 10
    c2 = CachedChatClient(inner, tmp_path / "c.jsonl", tmp_path / "f.jsonl")  # persisted cache
    c2.chat.completions.create(**kw)
    assert inner.n == 1


def test_failure_is_recorded_and_raised(tmp_path):
    c = CachedChatClient(FailingInner(), tmp_path / "c.jsonl", tmp_path / "f.jsonl", tag="t")
    with pytest.raises(TimeoutError):
        c.chat.completions.create(model="m", messages=[])
    rec = json.loads((tmp_path / "f.jsonl").read_text().strip())
    assert rec["error_type"] == "TimeoutError" and rec["tag"] == "t"


def test_require_key_missing(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr("src.utils.llm.REPO_ROOT", tmp_path)
    with pytest.raises(MissingAPIKeyError):
        require_key()


def test_cost_estimate():
    r = estimate_cost({"a": {"prompt_tokens": 1_000_000, "completion_tokens": 500_000}, "b": {"prompt_tokens": 1, "completion_tokens": 1}},
                      {"a": {"input": 1.0, "output": 2.0}})
    assert r["per_model"] == {"a": 2.0, "b": None} and r["usd_estimate_total"] == 2.0


def _summaries(spec):
    # one note per pre-change entity group, quoting old values (simulating a faithful summarizer)
    return [Summary(spec.episode_id, 0, "s0", "User: R is r0; X is x-secret; Z is z0", ["R", "X", "Z"]),
            Summary(spec.episode_id, 3, "s3", "User: A is a0, B is b0", ["A", "B"]),
            Summary(spec.episode_id, 1, "s1", "User: Z likes z0 only", ["Z"])]


def test_provenance_gating_and_leaks(mini_episode):
    spec = build_episode(mini_episode)
    oracle = maintain(spec, spec.gt_edges.keys())
    sm = _summaries(spec)
    excl = set()
    t0, n0 = visible_texts(spec, oracle, sm, "no_summary")
    t1, n1 = visible_texts(spec, oracle, sm, "summary_correct_provenance")
    t2, n2 = visible_texts(spec, oracle, sm, "summary_lost_provenance")
    assert (n0, n1, n2) == (0, 1, 3)          # correct provenance keeps only the benign Z note
    l0, l1, l2 = (leak_checks(spec, t, excl, 2) for t in (t0, t1, t2))
    assert l0["deleted_value_visible"] is False and l1["deleted_value_visible"] is False
    assert l2["deleted_value_visible"] is True
    assert any(l2["stale_cas_old_value_visible"]) and any(l2["stale_abs_old_value_visible"])
    assert not any(l1["stale_cas_old_value_visible"])
    cap = summary_capture(spec, sm, excl, 2)
    assert cap["deleted"] and cap["Cas:A"] and cap["Abs:B"]


def test_summarize_episode_uses_pre_change_sessions(mini_episode, tmp_path):
    for s in mini_episode["sessions"]:
        s["conversation"] = [{"role": "user", "content": f"hello from {s['session_id']}"}]
    c = CachedChatClient(EchoInner(), tmp_path / "c.jsonl", tmp_path / "f.jsonl")
    cfg = {"summarizer": {"model": "m", "temperature": 0, "seed": 0, "max_tokens": 10, "prompt": "Summ:\n{conversation}"}}
    out = summarize_episode(mini_episode, c, cfg)
    assert [m.session_index for m in out] == [0, 1, 2, 3]
    assert out[0].parents_correct == ["R", "X", "Z"] and "hello from s0" in out[0].text


def test_exact_mcnemar():
    assert exact_binomial_two_sided(0, 0) is None
    assert exact_binomial_two_sided(5, 5) == 1.0
    assert exact_binomial_two_sided(0, 10) == pytest.approx(2 / 1024)
