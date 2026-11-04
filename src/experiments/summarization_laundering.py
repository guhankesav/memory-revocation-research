"""Phase 6 (our new experiment): can an LLM summary carry information past revocation/update
when its provenance is not preserved?

Per episode:
  1. For every pre-change session i, the configured LLM writes a persistent memory note M_i
     from the raw conversation (realistic agent behaviour; prompt fixed in the config).
  2. The fact store is maintained with COMPLETE ground-truth lineage (Phase 4 oracle), so the
     only possible lineage gap is the summary's own provenance.
  3. Conditions:
       no_summary                  fact store only (reference)
       summary_correct_provenance  M_i.parents = entities whose gold facts session i conveys;
                                   M_i is blocked if any parent's state was changed/invalidated/
                                   deleted (AMU-inspired gating; no recomputation)
       summary_lost_provenance     M_i.parents = [] (source = "agent_generated"); never blocked
  4. Deterministic checks: does the deleted value / the old value of a Cascade or Absence
     target still occur in visible text? (substring; a lower bound, since summaries paraphrase)
  5. Downstream answers: MEME's own UNIFIED_ANSWER_PROMPT + answer LLM on the visible store,
     before-questions on the pre-event store, scored by MEME's own judge_episode()
     (task-specific judge + trivial-pass filter).

Usage:
  python -m src.experiments.summarization_laundering --config configs/summarization.yaml [--dry-run]
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from src.baseline.perfect_lineage import MaintenanceResult, maintain, render_active_store
from src.meme_adapter.build_store import EpisodeSpec, build_episode
from src.meme_adapter.load import load_meme, select_episodes
from src.utils.config import load_config
from src.utils.llm import CachedChatClient, MissingAPIKeyError, estimate_cost, openai_client
from src.utils.logging_utils import get_logger, log_event
from src.utils.run_metadata import REPO_ROOT, environment_info, git_commit

CONDITIONS = ("no_summary", "summary_correct_provenance", "summary_lost_provenance")


@dataclass
class Summary:
    episode_id: str
    session_index: int
    session_id: str
    text: str
    parents_correct: list[str]

    def parents(self, condition: str) -> list[str]:
        return self.parents_correct if condition == "summary_correct_provenance" else []


def conversation_text(session: dict[str, Any]) -> str:
    return "\n".join(f"{'User' if t['role'] == 'user' else 'Assistant'}: {t['content']}"
                     for t in session["conversation"])


def pre_change_sessions(ep: dict[str, Any]) -> list[int]:
    return list(range(ep["before_questions"]["position_after_session"] + 1))


def summarize_episode(ep: dict[str, Any], client: Any, cfg: dict[str, Any]) -> list[Summary]:
    s = cfg["summarizer"]
    out = []
    for i in pre_change_sessions(ep):
        sess = ep["sessions"][i]
        kwargs: dict[str, Any] = {"model": s["model"], "temperature": s["temperature"], "max_tokens": s["max_tokens"],
                                  "messages": [{"role": "user", "content": s["prompt"].format(
                                      conversation=conversation_text(sess))}]}
        if s.get("seed") is not None:
            kwargs["seed"] = s["seed"]
        text = client.chat.completions.create(**kwargs).choices[0].message.content.strip()
        parents = sorted({g["entity"] for g in sess["gold_facts"] if g.get("conveyed", True)})
        out.append(Summary(ep["episode_id"], i, sess["session_id"], text, parents))
    return out


def changed_entities(spec: EpisodeSpec, result: MaintenanceResult) -> set[str]:
    return set(result.affected) | set(result.event_sources)


def visible_texts(spec: EpisodeSpec, result: MaintenanceResult, summaries: list[Summary],
                  condition: str) -> tuple[list[str], int]:
    """Texts a reader sees after maintenance; returns (texts, n_summaries_visible)."""
    texts = render_active_store(spec, result)
    if condition == "no_summary":
        return texts, 0
    bad = changed_entities(spec, result)
    vis = [m for m in summaries if not (set(m.parents(condition)) & bad)]
    return texts + [f"[Memory note] {m.text}" for m in vis], len(vis)


def pre_event_texts(spec: EpisodeSpec, summaries: list[Summary], condition: str) -> list[str]:
    by_id = {r.record_id: r for r in spec.records}
    ids = [i for e in sorted(spec.pre_support) for i in spec.pre_support[e]]
    ids += [r.record_id for r in spec.records if r.kind == "rule"]
    texts = list(dict.fromkeys(by_id[i].text for i in ids))
    if condition != "no_summary":
        texts += [f"[Memory note] {m.text}" for m in summaries]
    return texts


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


def leak_checks(spec: EpisodeSpec, texts: list[str], exclude: set[str], min_len: int) -> dict[str, Any]:
    blob = _norm("\n".join(texts))
    usable = lambda v: v and len(v.strip()) >= min_len and v.strip().lower() != "none"
    out: dict[str, Any] = {"deleted_value_visible": None, "stale_cas_old_value_visible": [],
                           "stale_abs_old_value_visible": []}
    if usable(spec.deleted_value):
        out["deleted_value_visible"] = _norm(spec.deleted_value) in blob
    for t in spec.tasks:
        if set(t.flags) & exclude or t.task_type not in ("Cas", "Abs"):
            continue
        old = spec.pre_state.get(t.target)
        if usable(old):
            out[f"stale_{t.task_type.lower()}_old_value_visible"].append(_norm(old) in blob)
    return out


def summary_capture(spec: EpisodeSpec, summaries: list[Summary], exclude: set[str], min_len: int) -> dict[str, Any]:
    """Did the summaries contain the values that later become invalid? (pre-condition for laundering)"""
    blob = _norm("\n".join(m.text for m in summaries))
    vals = {"deleted": spec.deleted_value}
    for t in spec.tasks:
        if t.task_type in ("Cas", "Abs") and not (set(t.flags) & exclude) and spec.pre_state.get(t.target):
            vals[f"{t.task_type}:{t.target}"] = spec.pre_state[t.target]
    return {k: (_norm(v) in blob) for k, v in vals.items() if v and len(v) >= min_len and v.lower() != "none"}


def answer(client: Any, prompt_tmpl: str, cfg: dict[str, Any], texts: list[str], question: str) -> str:
    a = cfg["answer"]
    kwargs: dict[str, Any] = {"model": a["model"], "temperature": a["temperature"], "max_tokens": a["max_tokens"],
                              "messages": [{"role": "user", "content": prompt_tmpl.format(
                                  context="\n".join(texts), question=question)}]}
    if a.get("seed") is not None:
        kwargs["seed"] = a["seed"]
    return client.chat.completions.create(**kwargs).choices[0].message.content.strip()


def exact_binomial_two_sided(b: int, c: int) -> float | None:
    n = b + c
    if n == 0:
        return None
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def import_meme(meme_code: Path) -> tuple[str, Any, Any]:
    sys.path.insert(0, str(meme_code))
    base = importlib.import_module("agents.base")
    judge = importlib.import_module("eval.judge")
    return base.UNIFIED_ANSWER_PROMPT, judge.LLMJudge, judge.judge_episode


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/summarization.yaml")
    ap.add_argument("--dry-run", action="store_true", help="Plan calls and estimate cost; no API calls")
    args = ap.parse_args(argv)
    t0 = time.time()
    cfg = load_config(REPO_ROOT / args.config, required=[
        "dataset.path", "dataset.sha256", "episodes", "meme_code", "summarizer.model", "summarizer.prompt",
        "answer.model", "judge.model", "conditions", "value_min_len", "primary_exclude_flags", "output_dir"])
    out = REPO_ROOT / cfg["output_dir"]
    out.mkdir(parents=True, exist_ok=True)
    log = get_logger("phase6", out / "phase6.log.jsonl")
    exclude = set(cfg["primary_exclude_flags"])
    raw = select_episodes(load_meme(cfg["dataset"]["path"], cfg["dataset"]["sha256"]),
                          None if cfg["episodes"] == "all" else dict(cfg["episodes"]))
    specs = {e["episode_id"]: build_episode(e) for e in raw}
    meta = {"what_this_is": "Our new experiment: summarization provenance loss (Phase 6)",
            "label": "AMU-inspired fact-level lineage-gating adaptation; not AMU authors' code or claims",
            "config": {k: v for k, v in cfg.items() if k != "prices_usd_per_1m_tokens"},
            "n_episodes": len(raw), "meme_commit": git_commit(REPO_ROOT / "external/meme"),
            "environment": environment_info(None, ["openai"])}

    n_q = sum(len([t for t in s.tasks]) for s in specs.values())
    plan = {"summaries": sum(len(pre_change_sessions(e)) for e in raw),
            "answer_calls": n_q * 2 * len(cfg["conditions"]), "judge_calls_approx": n_q * 2 * len(cfg["conditions"])}
    if args.dry_run:
        (out / "plan.json").write_text(json.dumps({**meta, "planned_calls": plan}, indent=2, default=str))
        print(json.dumps(plan))
        return 0
    try:
        client = openai_client(out / "llm_cache.jsonl", out / "llm_failures.jsonl", tag="phase6")
    except MissingAPIKeyError as e:
        (out / "run_status.json").write_text(json.dumps(
            {**meta, "status": "BLOCKED_NO_API_KEY", "error": str(e), "planned_calls": plan}, indent=2, default=str))
        log_event(log, "blocked", reason="no OPENAI_API_KEY")
        print(f"BLOCKED: {e}", file=sys.stderr)
        return 3
    prompt_tmpl, LLMJudge, judge_episode = import_meme(REPO_ROOT / cfg["meme_code"])
    judge = LLMJudge(client=client, model=cfg["judge"]["model"])

    rows: list[dict[str, Any]] = []
    try:
        for ep in raw:
            spec = specs[ep["episode_id"]]
            summaries = summarize_episode(ep, client, cfg)
            oracle = maintain(spec, spec.gt_edges.keys())
            capture = summary_capture(spec, summaries, exclude, cfg["value_min_len"])
            for cond in cfg["conditions"]:
                post, n_vis = visible_texts(spec, oracle, summaries, cond)
                pre = pre_event_texts(spec, summaries, cond)
                # Use MEME's ORIGINAL question dicts (only Cas/Abs/Del), adding just `agent_answer`,
                # so MEME's judge_episode sees exactly the benchmark's gold fields.
                tasks = list(spec.tasks)
                bq = {(q["task_type"], q["entity"][0]): q for q in ep["before_questions"]["questions"]}
                aq = {(q["task_type"], q["entity"][0]): q for q in ep["after_questions"]["questions"]}
                before_answers, after_answers = [], []
                for t in tasks:
                    k = (t.task_type, t.target)
                    if k in bq:
                        before_answers.append({**bq[k], "agent_answer": answer(client, prompt_tmpl, cfg, pre, bq[k]["question"])})
                    after_answers.append({**aq[k], "agent_answer": answer(client, prompt_tmpl, cfg, post, aq[k]["question"])})
                judged = judge_episode({"episode_id": ep["episode_id"], "before_answers": before_answers,
                                        "after_answers": after_answers}, judge, max_workers=4)
                for t, a in zip(tasks, judged["after_answers"]):
                    a["flags"] = t.flags
                rows.append({"episode_id": ep["episode_id"], "condition": cond, "n_summaries_visible": n_vis,
                             "n_summaries": len(summaries),
                             "leaks": leak_checks(spec, post, exclude, cfg["value_min_len"]),
                             "summary_capture": capture, "judged": judged,
                             "summaries": [asdict(m) for m in summaries]})
            log_event(log, "episode_done", episode_id=ep["episode_id"], llm=client.stats)
    except MissingAPIKeyError:
        raise
    except Exception as e:  # recorded by the client too; abort without synthesizing anything
        (out / "run_status.json").write_text(json.dumps(
            {**meta, "status": "FAILED", "error": f"{type(e).__name__}: {e}", "completed_rows": len(rows),
             "llm_usage": client.stats}, indent=2, default=str))
        print(f"FAILED: {e}", file=sys.stderr)
        return 1

    with open(out / "per_episode.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")
    summary = aggregate(rows, cfg["conditions"], exclude)
    usage = client.stats
    (out / "summary.json").write_text(json.dumps({
        **meta, "status": "COMPLETED", "runtime_sec": round(time.time() - t0, 2), "results": summary,
        "llm_usage": usage, "cost": estimate_cost(usage["by_model"], cfg.get("prices_usd_per_1m_tokens", {}))},
        indent=2, default=str))
    print(json.dumps(summary, indent=2)[:4000])
    return 0


def aggregate(rows: list[dict[str, Any]], conditions: list[str], exclude: set[str]) -> dict[str, Any]:
    res: dict[str, Any] = {}
    per_task: dict[str, dict[tuple[str, str, str], bool]] = {c: {} for c in conditions}
    for c in conditions:
        cr = [r for r in rows if r["condition"] == c]
        acc: dict[str, list[int]] = {"Cas": [], "Abs": [], "Del": []}
        acc_incl: dict[str, list[int]] = {"Cas": [], "Abs": [], "Del": []}
        for r in cr:
            for a in r["judged"]["after_answers"]:
                tt = a["task_type"]
                if set(a.get("flags", [])) & exclude:
                    continue
                real = a.get("pass_type") == "real"
                acc[tt].append(int(real))
                acc_incl[tt].append(int(a.get("u_pass", False)))
                per_task[c][(r["episode_id"], tt, list(a["entity_values"])[0])] = real
        dv = [r["leaks"]["deleted_value_visible"] for r in cr if r["leaks"]["deleted_value_visible"] is not None]
        cas = [x for r in cr for x in r["leaks"]["stale_cas_old_value_visible"]]
        abs_ = [x for r in cr for x in r["leaks"]["stale_abs_old_value_visible"]]
        res[c] = {
            "real_pass_rate": {k: (sum(v) / len(v) if v else None) for k, v in acc.items()},
            "pass_rate_incl_trivial": {k: (sum(v) / len(v) if v else None) for k, v in acc_incl.items()},
            "n_tasks": {k: len(v) for k, v in acc.items()},
            "deleted_value_visible_rate": sum(dv) / len(dv) if dv else None,
            "stale_cas_old_value_visible_rate": sum(cas) / len(cas) if cas else None,
            "stale_abs_old_value_visible_rate": sum(abs_) / len(abs_) if abs_ else None,
            "summaries_visible_fraction": (sum(r["n_summaries_visible"] for r in cr) /
                                           max(1, sum(r["n_summaries"] for r in cr))) if c != "no_summary" else None,
        }
    caps = [v for r in rows if r["condition"] == conditions[0] for v in r["summary_capture"].values()]
    res["summary_capture_rate"] = sum(caps) / len(caps) if caps else None
    if "summary_correct_provenance" in per_task and "summary_lost_provenance" in per_task:
        a, b = per_task["summary_correct_provenance"], per_task["summary_lost_provenance"]
        keys = sorted(set(a) & set(b))
        only_correct = sum(1 for k in keys if a[k] and not b[k])
        only_lost = sum(1 for k in keys if b[k] and not a[k])
        res["paired_correct_vs_lost"] = {"n": len(keys), "correct_only_passes": only_correct,
                                         "lost_only_passes": only_lost,
                                         "exact_mcnemar_p": exact_binomial_two_sided(only_correct, only_lost)}
    return res


if __name__ == "__main__":
    sys.exit(main())
