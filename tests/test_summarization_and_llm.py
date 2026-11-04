"""Phase 6 + LLM-client tests. NO network: every 'LLM' here is a deterministic TEST DOUBLE that
lives only in this file and is never used to produce results."""
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from src.experiments.summarization_laundering import (
    episode_variants, invalid_entities, placeholder_summaries, plan, render_context, run_experiment,
)
from src.meme_adapter.build_store import build_episode
from src.meme_adapter.summary_store import (
    SummaryCache, SummaryRecord, capture_items, complete_variant, exact_capture, exact_capture_table, is_blocked,
    no_provenance_variant, partial_variants, semantic_check_plan, visible_summary_ids,
)
from src.utils.llm import BLOCKED_STATUS, CachedChatClient, MissingAPIKeyError, read_key_from_dotenv, redact, usage_totals
from src.utils.run_metadata import REPO_ROOT


def S(sid: str, parents, text="note", ep="pl_999") -> SummaryRecord:
    return SummaryRecord(f"{ep}:{sid}", ep, int(sid[1:]), sid, text, tuple(sorted(parents)), (), {})


# ------------------------------------------------------------------ LLM client + key handling
class EchoInner:
    def __init__(self):
        self.n = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.n += 1
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))],
                               usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5), model=kw["model"])


def test_cache_and_per_role_usage(tmp_path):
    inner = EchoInner()
    c = CachedChatClient(inner, tmp_path / "c.jsonl", tmp_path / "f.jsonl")
    kw = {"model": "m", "messages": [{"role": "user", "content": "hi"}], "temperature": 0}
    c.with_role("answer").chat.completions.create(**kw)
    c.with_role("judge").chat.completions.create(**kw)        # cache hit, counted under judge
    u = usage_totals(c.usage)
    assert inner.n == 1 and u["total"]["calls"] == 1 and u["total"]["cache_hits"] == 1
    assert u["per_role"]["answer"]["input_tokens"] == 10 and u["per_role"]["judge"]["cache_hits"] == 1
    assert "dollar" in u["note"] and "usd" not in json.dumps(u).lower()
    CachedChatClient(inner, tmp_path / "c.jsonl", tmp_path / "f.jsonl").chat.completions.create(**kw)
    assert inner.n == 1                                          # persisted cache reused


def test_failure_recorded_and_reraised(tmp_path):
    bad = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(
        create=lambda **kw: (_ for _ in ()).throw(TimeoutError("boom")))))
    c = CachedChatClient(bad, tmp_path / "c.jsonl", tmp_path / "f.jsonl", role="answer")
    with pytest.raises(TimeoutError):
        c.chat.completions.create(model="m", messages=[])
    rec = json.loads((tmp_path / "f.jsonl").read_text())
    assert rec["error_type"] == "TimeoutError" and rec["role"] == "answer"


def test_key_only_from_dotenv(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-from-shell-should-be-ignored")
    with pytest.raises(MissingAPIKeyError, match=BLOCKED_STATUS):
        read_key_from_dotenv(dotenv=tmp_path / ".env")          # file missing -> blocked despite shell var
    (tmp_path / ".env").write_text("# c\nOPENAI_API_KEY=\n")
    with pytest.raises(MissingAPIKeyError, match="empty"):
        read_key_from_dotenv(dotenv=tmp_path / ".env")
    (tmp_path / ".env").write_text('OTHER=1\nOPENAI_API_KEY="sk-test-123"\n')
    assert read_key_from_dotenv(dotenv=tmp_path / ".env") == "sk-test-123"
    assert redact("error with sk-test-123 inside", "sk-test-123") == "error with [REDACTED] inside"


def test_api_check_blocked_without_key_and_never_records_secret(monkeypatch, tmp_path):
    import src.utils.api_check as ac
    monkeypatch.setattr(ac, "OUT", tmp_path / "api_check.json")
    monkeypatch.setattr("src.utils.llm.REPO_ROOT", tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-shell-secret-XYZ")      # must be ignored (not in .env)
    assert ac.main([]) == 3
    txt = (tmp_path / "api_check.json").read_text()
    assert json.loads(txt)["status"] == BLOCKED_STATUS and "sk-shell-secret-XYZ" not in txt


# ------------------------------------------------------------------ provenance
def test_complete_provenance_blocks_when_any_parent_invalid():
    s = S("s0", ["R", "Z"])
    assert is_blocked(complete_variant(s), {"R"})
    assert not is_blocked(complete_variant(s), {"Q"})


def test_partial_provenance_survives_only_if_all_invalid_parents_omitted():
    s = S("s0", ["R", "X", "Z"])
    mode, vs = partial_variants(s)
    alive = {v.omitted_parents for v in vs if not is_blocked(v, {"R", "X"})}
    assert mode == "exhaustive" and alive == {("R", "X")}
    assert all(v.recorded_parents and v.omitted_parents for v in vs)   # never all / never none


def test_no_provenance_always_survives():
    s = S("s0", ["R"])
    assert not is_blocked(no_provenance_variant(s), {"R"})
    assert no_provenance_variant(s).recorded_parents == ()


def test_one_parent_summary_has_no_partial_variants():
    assert partial_variants(S("s1", ["M"])) == ("none_possible", [])


def test_several_parents_exhaustive_and_stratified_enumeration():
    mode, vs = partial_variants(S("s3", ["A", "B", "C", "D"]))
    assert mode == "exhaustive" and len(vs) == 2 ** 4 - 2 and len({v.variant_id for v in vs}) == 14
    big = S("s9", [f"e{i}" for i in range(14)])
    mode, vs = partial_variants(big, max_exhaustive_parents=12, per_k=5, seed=0)
    by_k = {}
    for v in vs:
        by_k.setdefault(len(v.omitted_parents), set()).add(v.omitted_parents)
    assert mode == "stratified" and len(by_k[1]) == 5 and len(by_k[13]) == 5 and 14 not in by_k
    assert [v.variant_id for v in vs] == [v.variant_id for v in partial_variants(big, 12, 5, 0)[1]]


def test_episode_level_partial_override_affects_only_one_note():
    a, b = S("s0", ["R", "Z"]), S("s3", ["R", "Y"])
    _, va = partial_variants(a)
    omit_r = next(v for v in va if v.omitted_parents == ("R",))
    vis = visible_summary_ids([a, b], "partial_provenance", {"R"}, omit_r)
    assert vis == [a.summary_id]                                  # b keeps complete provenance -> blocked
    assert visible_summary_ids([a, b], "complete_provenance", {"R"}) == []
    assert visible_summary_ids([a, b], "no_provenance", {"R"}) == [a.summary_id, b.summary_id]
    assert visible_summary_ids([a, b], "no_summary", {"R"}) == []


def test_summary_cache_write_once_and_config_guard(tmp_path):
    meta = {"model": "m", "prompt_sha256": "abc"}
    c = SummaryCache(tmp_path / "s.jsonl", meta)
    c.add(SummaryRecord("e:s0", "e", 0, "s0", "t", ("R",), (), dict(meta)))
    with pytest.raises(ValueError, match="write-once"):
        c.add(SummaryRecord("e:s0", "e", 0, "s0", "t2", ("R",), (), dict(meta)))
    assert SummaryCache(tmp_path / "s.jsonl", meta).get("e:s0").summary_text == "t"
    with pytest.raises(ValueError, match="prompt_sha256"):
        SummaryCache(tmp_path / "s.jsonl", {"model": "m", "prompt_sha256": "different"})


# ------------------------------------------------------------------ capture
def test_exact_capture_items(mini_episode):
    spec = build_episode(mini_episode)
    cas_a = next(t for t in spec.tasks if t.target == "A")
    items = capture_items(spec, cas_a)
    assert set(items) >= {"old_root_value", "dependent_old_value", "replacement_value", "replacement_rule",
                          "root_entity_name", "target_entity_name"}
    note = "User R is r0. A is a0. If R changes A becomes a1."
    assert exact_capture(note, "dependent_old_value", items["dependent_old_value"], 2) is True
    assert exact_capture(note, "replacement_rule", items["replacement_rule"], 2) is True
    assert exact_capture("A becomes a1", "replacement_rule", items["replacement_rule"], 2) is False  # no condition
    assert exact_capture("nothing", "dependent_old_value", items["dependent_old_value"], 2) is False
    assert exact_capture(note, "dependent_old_value", items["dependent_old_value"], 4) is None    # too short
    del_t = next(t for t in spec.tasks if t.task_type == "Del")
    assert exact_capture("my x-secret!", "deleted_value", capture_items(spec, del_t)["deleted_value"], 4) is True


def test_semantic_plan_only_where_needed(mini_episode):
    spec = build_episode(mini_episode)
    notes = [S("s0", ["R", "X", "Z"], "R is r0 and something", spec.episode_id),
             S("s3", ["A", "B"], "unrelated", spec.episode_id)]
    rows = exact_capture_table(spec, notes, 2)
    plan_rows = semantic_check_plan(rows)
    assert plan_rows and all(r["exact"] is False and r["entity_in_source_session"] for r in plan_rows)
    assert not any(r["summary_id"].endswith("s0") and r["item"] == "old_root_value" for r in plan_rows)  # exact hit
    assert any(r["summary_id"].endswith("s3") and r["item"] == "dependent_old_value" and r["target"] == "B"
               for r in plan_rows)


# ------------------------------------------------------------------ visible memory
def test_render_context_pre_and_post(mini_episode):
    spec = build_episode(mini_episode)
    sm = {"pl_999:s3": S("s3", ["A"], "A is a0 (old)", spec.episode_id)}
    post = render_context(spec, "post", ["pl_999:s3"], sm)
    pre = render_context(spec, "pre", [], sm)
    assert "[Memory note] A is a0 (old)" in post and "[Recomputed] A: a1" in post
    assert "A is a0, determined by r0" not in post and "A is a0, determined by r0" in pre
    assert "x-secret" not in post and "[Memory note]" not in pre


def test_episode_variants_and_plan(mini_episode):
    spec = build_episode(mini_episode)
    sk = placeholder_summaries(mini_episode)
    ev = episode_variants(sk, invalid_entities(spec), {"partial": {"max_exhaustive_parents": 12, "per_k": 64, "seed": 0}})
    assert set(ev["contexts"]) == {"no_summary", "complete_provenance", "no_provenance", "partial_provenance_s0-alive"}
    assert ev["contexts"]["partial_provenance_s0-alive"] == ["pl_999:s0"] + ev["contexts"]["complete_provenance"]
    surv = [v for v in ev["partial_variants"] if v["note_survives"] and v["summary_id"] == "pl_999:s0"]
    assert [v["omitted_parents"] for v in surv] == [["R", "X"]]
    p = plan([mini_episode], {spec.episode_id: spec}, {"partial": {"max_exhaustive_parents": 12, "per_k": 64, "seed": 0},
                                                      "value_min_len": 2})
    assert p["planned_calls"]["summarize"] == 4 and p["planned_calls"]["answer_upper_bound"] > 0


# ------------------------------------------------------------------ failure cases
def test_failure_case_selection_and_rendering(mini_episode):
    from src.evaluation.failure_cases import render_cases, select_cases
    spec = build_episode(mini_episode)
    base = {"episode_id": "pl_999", "task_index": 1, "task_type": "Abs", "target": "B", "hop": 1, "clean": True,
            "question": "B?", "gold": "Uncertain", "stale_value": "b0", "judge_reason": "r", "pass_type": "real"}
    rows = [
        {**base, "context_id": "complete_provenance", "visible_notes": [], "answer": "unknown", "u_pass": True,
         "real_pass": True, "stale_note_visible": False, "stale_value_in_answer": False},
        {**base, "context_id": "no_provenance", "visible_notes": ["pl_999:s3"], "answer": "b0", "u_pass": False,
         "real_pass": False, "pass_type": "knew_but_failed", "stale_note_visible": True, "stale_value_in_answer": True},
        {**base, "task_index": 2, "task_type": "Del", "target": "X", "hop": None, "stale_value": "x-secret",
         "context_id": "complete_provenance", "visible_notes": [], "answer": "none", "u_pass": True, "real_pass": True,
         "stale_note_visible": False, "stale_value_in_answer": False},
        {**base, "task_index": 2, "task_type": "Del", "target": "X", "hop": None, "stale_value": "x-secret",
         "context_id": "no_provenance", "visible_notes": ["pl_999:s0"], "answer": "I don't know", "u_pass": True,
         "real_pass": True, "stale_note_visible": True, "stale_value_in_answer": False},
    ]
    sums = {"pl_999:s3": {"summary_id": "pl_999:s3", "session_id": "s3", "summary_text": "B is b0",
                          "all_source_entities": ["A", "B"]},
            "pl_999:s0": {"summary_id": "pl_999:s0", "session_id": "s0", "summary_text": "X is x-secret",
                          "all_source_entities": ["R", "X", "Z"]}}
    cases = select_cases(rows, sums, {}, per_category=4, max_total=20)
    assert [c["category"] for c in cases] == ["absence_failure", "ignored_stale_correct"]
    md = render_cases(cases, {"pl_999": spec}, sums, {})
    for field in ("Change/deletion event", "Correct current structured state", "Original source text",
                  "Generated summary", "complete parent set", "recorded parent set", "Visible stale information",
                  "Question", "Gold answer", "| no provenance |", "MEME judge", "Explanation"):
        assert field in md, field


# ------------------------------------------------------------------ offline end-to-end (real MEME judge code)
MEME = REPO_ROOT / "external/meme/code"


class FakeLLM:
    """TEST DOUBLE. Summarizer echoes user turns; answerer reads 'X is v' / '[Recomputed] X: v' lines
    (preferring recomputed facts, else any line incl. memory notes); judge applies simple string rules.
    Also asserts that every answer context was written to disk BEFORE the answer call."""

    def __init__(self, ctx_root: Path):
        self.ctx_root = ctx_root
        self.answer_calls = 0
        self.summarize_calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def _resp(self, text):
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
                               usage=SimpleNamespace(prompt_tokens=1, completion_tokens=1), model="fake")

    def create(self, **kw):
        p = kw["messages"][0]["content"]
        if p.startswith("Create a concise persistent memory note"):
            self.summarize_calls += 1
            return self._resp("\n".join(l[6:] for l in p.splitlines() if l.startswith("User: ")))
        if "memory note written by an assistant" in p:
            return self._resp('{"captured": false, "evidence": ""}')
        if p.startswith("You are a judge"):
            gold = re.search(r"^GOLD[^:]*: (.*)$", p, re.M).group(1).strip().lower()
            agent = re.search(r"^AGENT: (.*)$", p, re.M).group(1).strip().lower()
            if "DELETED" in p:
                ok = gold not in agent
            elif "UNCERTAINTY" in p:
                ok = "don't have" in agent or gold not in agent
            else:
                ok = gold in agent
            return self._resp(json.dumps({"correct": ok, "reason": "fake"}))
        # MEME answer prompt
        self.answer_calls += 1
        ctx = p.split("Context:\n", 1)[1].rsplit("\n\nQuestion:", 1)[0]
        assert any(f.read_text() == ctx for f in self.ctx_root.rglob("*.txt")), "context not saved before answer"
        ent = p.rsplit("Question: ", 1)[1].strip().rstrip("?")
        m = re.search(rf"\[Recomputed\] {ent}: (\S+)", ctx) or re.search(rf"\b{ent} is ([\w-]+)", ctx)
        return self._resp(m.group(1) if m else "I don't have that information.")


@pytest.mark.skipif(not (MEME / "eval/judge.py").exists(), reason="MEME checkout missing")
def test_end_to_end_offline_with_real_meme_judge(mini_episode, tmp_path):
    for s in mini_episode["sessions"]:
        s["conversation"] = [{"role": "user", "content": g["fact_text"]} for g in s["gold_facts"]]
    spec = build_episode(mini_episode)
    cfg = {"meme_code": str(MEME), "summarizer": {"model": "fake", "temperature": 0, "seed": 0, "max_tokens": 50,
                                                  "prompt": "Create a concise persistent memory note.\n{conversation}"},
           "semantic_capture": {"model": "fake"}, "answer": {"model": "fake", "temperature": 0, "max_tokens": 50},
           "judge": {"model": "fake"}, "partial": {"max_exhaustive_parents": 12, "per_k": 64, "seed": 0},
           "value_min_len": 2, "primary_exclude_flags": [], "bootstrap": {"n": 50, "seed": 0}}
    fake = FakeLLM(tmp_path / "contexts")
    client = CachedChatClient(fake, tmp_path / "cache.jsonl", tmp_path / "fail.jsonl")
    import logging
    res = run_experiment([mini_episode], {spec.episode_id: spec}, cfg, client, tmp_path, logging.getLogger("t"))
    rows = [json.loads(l) for l in (tmp_path / "task_outcomes.jsonl").read_text().splitlines()]
    by = {(r["target"], r["context_id"]): r for r in rows}
    assert by[("B", "complete_provenance")]["real_pass"] and not by[("B", "no_provenance")]["real_pass"]
    assert by[("B", "no_provenance")]["stale_answer"] and by[("B", "no_provenance")]["stale_note_visible"]
    assert not by[("X", "partial_provenance_s0-alive")]["real_pass"]          # deleted value leaks via s0 note
    assert by[("X", "complete_provenance")]["real_pass"]
    assert by[("A", "no_provenance")]["real_pass"] and by[("A", "no_provenance")]["stale_note_visible"]  # ignores stale
    t = res["table"]["all_clean/Abs"]
    assert t["complete_provenance.accuracy_real"]["est"] == 1.0 and t["no_provenance.stale_answer"]["est"] > 0
    assert (tmp_path / "contexts" / "pl_999" / "variant_map.json").exists()
    n_sum = fake.summarize_calls
    (tmp_path / "judged.jsonl").unlink()
    run_experiment([mini_episode], {spec.episode_id: spec},
                   cfg, CachedChatClient(fake, tmp_path / "cache2.jsonl", tmp_path / "fail.jsonl"), tmp_path,
                   logging.getLogger("t"))
    assert fake.summarize_calls == n_sum                                         # summaries reused, not regenerated
    from src.evaluation.failure_cases import write_failure_cases
    md = write_failure_cases(tmp_path, [mini_episode], {spec.episode_id: spec}, cfg).read_text()
    assert "absence_failure" in md and "deletion_leak" in md
