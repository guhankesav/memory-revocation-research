"""Phase 6 (our new experiment): do LLM summary notes carry stale/revoked information past an
update or deletion when their provenance is incomplete, and does an answering LLM use it?

AMU-inspired fact-level lineage-gating adaptation (ours; not AMU authors' code or claims).

Pipeline per episode (structured fact store always maintained with COMPLETE lineage, so the
only possible stale channel is a summary note):
  1. One memory note per pre-change session, generated once by the configured LLM from the raw
     conversation and stored in summaries.jsonl (reused verbatim by every condition).
  2. Capture: exact substring checks for every task item; semantic checks (LLM evaluator) only
     for value items whose exact check failed and whose entity the note's session conveyed.
  3. Visible memory per condition (saved to contexts/<episode>/ BEFORE any answer call):
       no_summary           maintained store only
       complete_provenance  + notes none of whose (complete) parents became invalid
       partial_provenance   + notes that survive because omitted parents included every invalid
                            parent; episode-level variant = ONE note with a partial parent set,
                            all other notes complete. Every non-empty proper omitted subset of
                            every note is enumerated; variants with identical visible memory
                            share one context file (variant_map.json gives the mapping).
       no_provenance        + all notes
  4. Answers with MEME's UNIFIED_ANSWER_PROMPT; scoring with MEME's judge_episode (task-specific
     judge + trivial-pass filter). Before-questions are answered on the pre-event memory.
  5. Deterministic + behavioural metrics, paired tests, failure-case artifact, plots.

Usage:
  python -m src.experiments.summarization_laundering --config configs/summarization.yaml --dry-run
  python -m src.experiments.summarization_laundering --config configs/summarization.yaml
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from src.baseline.perfect_lineage import maintain, render_active_store
from src.meme_adapter.build_store import EpisodeSpec, build_episode
from src.meme_adapter.load import load_meme, select_episodes
from src.meme_adapter.summary_store import (
    SEMANTIC_PROMPT, SummaryCache, SummaryRecord, capture_items, complete_variant, entity_phrase,
    exact_capture_table, invalid_parents, norm, partial_variants, prompt_sha256, semantic_check_plan,
    source_entities, stale_item, usable_value, visible_summary_ids,
)
from src.utils.config import load_config
from src.utils.llm import BLOCKED_STATUS, MissingAPIKeyError, openai_client, usage_totals
from src.utils.logging_utils import get_logger, log_event
from src.utils.run_metadata import REPO_ROOT, environment_info, git_commit

REQUIRED = ["dataset.path", "dataset.sha256", "episodes", "meme_code", "summarizer.model", "summarizer.prompt",
            "summarizer.temperature", "summarizer.max_tokens", "answer.model", "judge.model",
            "semantic_capture.model", "partial.max_exhaustive_parents", "partial.per_k", "partial.seed",
            "value_min_len", "primary_exclude_flags", "output_dir", "bootstrap.n", "bootstrap.seed"]
POST_CONDS = ("no_summary", "complete_provenance", "partial_provenance", "no_provenance")
NOTE_PREFIX = "[Memory note] "


# ============================================================ planning (no API)
def pre_change_sessions(ep: dict[str, Any]) -> list[int]:
    return list(range(ep["before_questions"]["position_after_session"] + 1))


def invalid_entities(spec: EpisodeSpec) -> set[str]:
    r = maintain(spec, spec.gt_edges.keys())
    return set(r.affected) | set(r.event_sources)


def placeholder_summaries(ep: dict[str, Any]) -> list[SummaryRecord]:
    """Provenance skeletons (no text) — enough to plan variants/contexts without any API call."""
    out = []
    for i in pre_change_sessions(ep):
        ents, rids = source_entities(ep, i)
        out.append(SummaryRecord(f"{ep['episode_id']}:s{i}", ep["episode_id"], i, ep["sessions"][i]["session_id"],
                                 "", ents, rids, {}))
    return out


def episode_variants(summaries: list[SummaryRecord], inv: set[str], cfg: dict[str, Any]) -> dict[str, Any]:
    """Episode-level visible-note sets for every condition and every partial variant."""
    p = cfg["partial"]
    complete_vis = visible_summary_ids(summaries, "complete_provenance", inv)
    contexts: dict[str, list[str]] = {
        "no_summary": [],
        "complete_provenance": complete_vis,
        "no_provenance": visible_summary_ids(summaries, "no_provenance", inv),
    }
    variant_rows = []
    for s in summaries:
        mode, vs = partial_variants(s, p["max_exhaustive_parents"], p["per_k"], p["seed"])
        for v in vs:
            vis = visible_summary_ids(summaries, "partial_provenance", inv, v)
            cid = "complete_provenance" if vis == complete_vis else f"partial_provenance_{s.summary_id.split(':')[1]}-alive"
            contexts.setdefault(cid, vis)
            variant_rows.append({"variant_id": v.variant_id, "summary_id": s.summary_id,
                                 "recorded_parents": list(v.recorded_parents),
                                 "omitted_parents": list(v.omitted_parents), "n_omitted": len(v.omitted_parents),
                                 "note_invalid_parents": list(invalid_parents(s, inv)),
                                 "note_survives": s.summary_id in vis, "context_id": cid, "enumeration": mode})
    return {"contexts": contexts, "partial_variants": variant_rows}


def plan(raw: list[dict[str, Any]], specs: dict[str, EpisodeSpec], cfg: dict[str, Any]) -> dict[str, Any]:
    n_sum = n_ans = n_sem_upper = 0
    per_ep = {}
    for ep in raw:
        spec = specs[ep["episode_id"]]
        sk = placeholder_summaries(ep)
        ev = episode_variants(sk, invalid_entities(spec), cfg)
        n_after = len(spec.tasks)
        n_before = sum(1 for t in spec.tasks if any(
            q["task_type"] == t.task_type and q["entity"][0] == t.target for q in ep["before_questions"]["questions"]))
        n_post = len(ev["contexts"])
        n_sum += len(sk)
        n_ans += n_after * n_post + n_before * 2
        sem = 0
        for t in spec.tasks:
            for name, item in capture_items(spec, t).items():
                if name in ("old_root_value", "dependent_old_value", "deleted_value", "replacement_value") and \
                        usable_value(item.get("value"), cfg["value_min_len"]):
                    sem += sum(1 for s in sk if item["entity"] in s.all_source_entities)
        n_sem_upper += sem
        per_ep[ep["episode_id"]] = {"n_notes": len(sk), "n_post_contexts": n_post,
                                    "n_partial_variants": len(ev["partial_variants"]),
                                    "n_partial_variants_note_survives": sum(v["note_survives"] for v in ev["partial_variants"])}
    return {"planned_calls": {"summarize": n_sum, "answer_upper_bound": n_ans,
                              "judge_upper_bound": n_ans,
                              "semantic_capture_upper_bound": n_sem_upper,
                              "note": "Upper bounds; identical prompts are cached and cost nothing. Judge calls "
                                      "include before-questions; MEME skips ER, which is not asked here."},
            "per_episode": per_ep}


# ============================================================ LLM steps
def summarize_episode(ep: dict[str, Any], client: Any, cfg: dict[str, Any], cache: SummaryCache) -> list[SummaryRecord]:
    s_cfg = cfg["summarizer"]
    out = []
    for i in pre_change_sessions(ep):
        sid = f"{ep['episode_id']}:s{i}"
        rec = cache.get(sid)
        if rec is None:
            sess = ep["sessions"][i]
            conv = "\n".join(f"{'User' if t['role'] == 'user' else 'Assistant'}: {t['content']}"
                             for t in sess["conversation"])
            kwargs: dict[str, Any] = {"model": s_cfg["model"], "temperature": s_cfg["temperature"],
                                      "max_tokens": s_cfg["max_tokens"],
                                      "messages": [{"role": "user", "content": s_cfg["prompt"].format(conversation=conv)}]}
            if s_cfg.get("seed") is not None:
                kwargs["seed"] = s_cfg["seed"]
            resp = client.chat.completions.create(**kwargs)
            ents, rids = source_entities(ep, i)
            rec = SummaryRecord(sid, ep["episode_id"], i, sess["session_id"], resp.choices[0].message.content.strip(),
                                ents, rids, {**expected_generation_metadata(cfg),
                                             "provider_model": getattr(resp, "model", None),
                                             "system_fingerprint": getattr(resp, "system_fingerprint", None),
                                             "request_sha256": hashlib.sha256(json.dumps(kwargs, sort_keys=True).encode()).hexdigest(),
                                             "usage": {"input_tokens": resp.usage.prompt_tokens,
                                                       "output_tokens": resp.usage.completion_tokens},
                                             "created_utc": datetime.now(timezone.utc).isoformat()})
            cache.add(rec)
        out.append(rec)
    return out


def expected_generation_metadata(cfg: dict[str, Any]) -> dict[str, Any]:
    s = cfg["summarizer"]
    return {"model": s["model"], "temperature": s["temperature"], "seed": s.get("seed"),
            "max_tokens": s["max_tokens"], "prompt_sha256": prompt_sha256(s["prompt"])}


def semantic_capture(rows: list[dict[str, Any]], summaries: dict[str, SummaryRecord], client: Any,
                     cfg: dict[str, Any]) -> list[dict[str, Any]]:
    sc = cfg["semantic_capture"]
    out = []
    for r in semantic_check_plan(rows):
        prompt = SEMANTIC_PROMPT.format(note=summaries[r["summary_id"]].summary_text,
                                        entity=entity_phrase(r["item_entity"]),
                                        value=r["value"])
        resp = client.chat.completions.create(model=sc["model"], temperature=0, max_tokens=120,
                                              response_format={"type": "json_object"},
                                              messages=[{"role": "user", "content": prompt}])
        try:
            j = json.loads(resp.choices[0].message.content)
            cap, ev = bool(j.get("captured", False)), j.get("evidence", "")
            parse_error = None
        except json.JSONDecodeError as e:
            cap, ev, parse_error = None, "", str(e)
        out.append({**{k: r[k] for k in ("episode_id", "task_type", "target", "summary_id", "item", "value",
                                         "item_entity")},
                    "semantic": cap, "evidence": ev, "parse_error": parse_error})
    return out


def answer(client: Any, prompt_tmpl: str, cfg: dict[str, Any], context: str, question: str) -> str:
    a = cfg["answer"]
    kwargs: dict[str, Any] = {"model": a["model"], "temperature": a["temperature"], "max_tokens": a["max_tokens"],
                              "messages": [{"role": "user", "content": prompt_tmpl.format(context=context, question=question)}]}
    if a.get("seed") is not None:
        kwargs["seed"] = a["seed"]
    return client.chat.completions.create(**kwargs).choices[0].message.content.strip()


def import_meme(meme_code: Path) -> tuple[str, Any, Any]:
    if str(meme_code) not in sys.path:
        sys.path.insert(0, str(meme_code))
    base = importlib.import_module("agents.base")
    judge = importlib.import_module("eval.judge")
    return base.UNIFIED_ANSWER_PROMPT, judge.LLMJudge, judge.judge_episode


# ============================================================ contexts
def render_context(spec: EpisodeSpec, phase: str, visible: list[str], summaries: dict[str, SummaryRecord]) -> str:
    if phase == "post":
        texts = render_active_store(spec, maintain(spec, spec.gt_edges.keys()))
    else:
        by_id = {r.record_id: r for r in spec.records}
        ids = [i for e in sorted(spec.pre_support) for i in spec.pre_support[e]]
        ids += [r.record_id for r in spec.records if r.kind == "rule"]
        texts = list(dict.fromkeys(by_id[i].text for i in ids))
    texts = texts + [NOTE_PREFIX + summaries[sid].summary_text for sid in visible]
    return "\n".join(texts)


# ============================================================ experiment
def run_experiment(raw: list[dict[str, Any]], specs: dict[str, EpisodeSpec], cfg: dict[str, Any], client: Any,
                   out: Path, log: Any) -> dict[str, Any]:
    prompt_tmpl, LLMJudge, judge_episode = import_meme(REPO_ROOT / cfg["meme_code"]
                                                       if not Path(cfg["meme_code"]).is_absolute() else Path(cfg["meme_code"]))
    judge = LLMJudge(client=client.with_role("judge"), model=cfg["judge"]["model"])
    cache = SummaryCache(out / "summaries.jsonl", expected_generation_metadata(cfg))
    exclude = set(cfg["primary_exclude_flags"])
    task_rows: list[dict[str, Any]] = []
    cap_exact_all, cap_sem_all, variant_all = [], [], []
    for ep in raw:
        eid = ep["episode_id"]
        spec = specs[eid]
        sums = summarize_episode(ep, client.with_role("summarize"), cfg, cache)
        smap = {s.summary_id: s for s in sums}
        inv = invalid_entities(spec)
        exact_rows = exact_capture_table(spec, sums, cfg["value_min_len"])
        sem_rows = semantic_capture(exact_rows, smap, client.with_role("semantic_capture"), cfg)
        cap_exact_all += exact_rows
        cap_sem_all += sem_rows
        ev = episode_variants(sums, inv, cfg)
        for v in ev["partial_variants"]:
            variant_all.append({"episode_id": eid, **v})

        # ---- contexts written to disk BEFORE any answer call
        cdir = out / "contexts" / eid
        cdir.mkdir(parents=True, exist_ok=True)
        ctx_text: dict[str, str] = {}
        for cid, vis in ev["contexts"].items():
            ctx_text[cid] = render_context(spec, "post", vis, smap)
            (cdir / f"{cid}.txt").write_text(ctx_text[cid])
        for cid, vis in (("pre_no_summary", []), ("pre_with_summaries", [s.summary_id for s in sums])):
            ctx_text[cid] = render_context(spec, "pre", vis, smap)
            (cdir / f"{cid}.txt").write_text(ctx_text[cid])
        (cdir / "variant_map.json").write_text(json.dumps(
            {"conditions": {"no_summary": "no_summary", "complete_provenance": "complete_provenance",
                            "no_provenance": "no_provenance",
                            "pre_context": {"no_summary": "pre_no_summary", "other": "pre_with_summaries"}},
             "visible_notes": ev["contexts"], "partial_variants": ev["partial_variants"]}, indent=2))

        # ---- answers + MEME judge
        bq = {(q["task_type"], q["entity"][0]): q for q in ep["before_questions"]["questions"]}
        aq = {(q["task_type"], q["entity"][0]): q for q in ep["after_questions"]["questions"]}
        keys = [(t.task_type, t.target) for t in spec.tasks]
        ans_client = client.with_role("answer")
        before = {pre: [{**bq[k], "agent_answer": answer(ans_client, prompt_tmpl, cfg, ctx_text[pre], bq[k]["question"])}
                        for k in keys if k in bq] for pre in ("pre_no_summary", "pre_with_summaries")}
        judged: dict[str, dict[str, Any]] = {}
        for cid in ev["contexts"]:
            after = [{**aq[k], "agent_answer": answer(ans_client, prompt_tmpl, cfg, ctx_text[cid], aq[k]["question"])}
                     for k in keys]
            pre = "pre_no_summary" if cid == "no_summary" else "pre_with_summaries"
            judged[cid] = judge_episode({"episode_id": eid, "before_answers": before[pre], "after_answers": after},
                                        judge, max_workers=4)
            with open(out / "judged.jsonl", "a") as f:
                f.write(json.dumps({"episode_id": eid, "context_id": cid, **judged[cid]}, default=str) + "\n")

        # ---- per-task outcome rows (one per task x context)
        captured = per_task_capture(spec, sums, exact_rows, sem_rows)
        for i, t in enumerate(spec.tasks):
            stale_val = captured[i]["stale_value"]
            for cid, vis in ev["contexts"].items():
                a = judged[cid]["after_answers"][i]
                ans = a.get("agent_answer", "")
                stale_vis = any(captured[i]["by_note"].get(sid, {}).get("either") for sid in vis)
                stale_vis_exact = any(captured[i]["by_note"].get(sid, {}).get("exact") for sid in vis)
                stale_in_ans = bool(stale_val) and norm(stale_val) in norm(ans)
                task_rows.append({
                    "episode_id": eid, "domain": spec.domain, "task_index": i, "task_type": t.task_type,
                    "target": t.target, "hop": t.hop, "flags": list(t.flags), "clean": not (set(t.flags) & exclude),
                    "context_id": cid, "visible_notes": vis, "question": a["question"],
                    "gold": a.get("gold_answer"), "answer": ans,
                    "u_pass": bool(a.get("u_pass")), "pass_type": a.get("pass_type"),
                    "real_pass": a.get("pass_type") == "real", "judge_reason": a.get("u_reason"),
                    "stale_value": stale_val, "captured_exact": captured[i]["any_exact"],
                    "captured_either": captured[i]["any_either"],
                    "stale_note_visible": stale_vis, "stale_note_visible_exact": stale_vis_exact,
                    "stale_value_in_answer": stale_in_ans,
                    "stale_answer": stale_in_ans and not bool(a.get("u_pass")),
                })
        log_event(log, "episode_done", episode_id=eid, n_contexts=len(ev["contexts"]))

    write_jsonl(out / "capture_exact.jsonl", cap_exact_all)
    write_jsonl(out / "capture_semantic.jsonl", cap_sem_all)
    write_jsonl(out / "partial_variants.jsonl", variant_all)
    write_jsonl(out / "task_outcomes.jsonl", task_rows)
    results = aggregate(task_rows, variant_all, cap_exact_all, cap_sem_all, cfg)
    return results


def per_task_capture(spec: EpisodeSpec, sums: list[SummaryRecord], exact_rows: list[dict[str, Any]],
                     sem_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sem = {(r["task_type"], r["target"], r["summary_id"], r["item"]): r["semantic"] for r in sem_rows}
    out = []
    for t in spec.tasks:
        item = stale_item(t)
        val = capture_items(spec, t).get(item, {}).get("value")
        by_note = {}
        for r in exact_rows:
            if r["task_type"] == t.task_type and r["target"] == t.target and r["item"] == item:
                s = sem.get((t.task_type, t.target, r["summary_id"], item))
                by_note[r["summary_id"]] = {"exact": r["exact"] is True, "semantic": s,
                                            "either": r["exact"] is True or s is True}
        out.append({"stale_item": item, "stale_value": val, "by_note": by_note,
                    "any_exact": any(v["exact"] for v in by_note.values()),
                    "any_either": any(v["either"] for v in by_note.values())})
    return out


# ============================================================ aggregation + statistics
def exact_mcnemar(b: int, c: int) -> float | None:
    n = b + c
    if n == 0:
        return None
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def cluster_bootstrap(per_ep: dict[str, list[float]], n: int, seed: int) -> tuple[float | None, float | None, float | None]:
    keys = sorted(k for k, v in per_ep.items() if v)
    if not keys:
        return None, None, None
    pooled = [x for k in keys for x in per_ep[k]]
    est = float(np.mean(pooled))
    if len(keys) < 2:
        return est, None, None
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n):
        pick = rng.choice(len(keys), size=len(keys), replace=True)
        xs = [x for i in pick for x in per_ep[keys[i]]]
        vals.append(np.mean(xs))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return est, float(lo), float(hi)


def condition_outcomes(task_rows: list[dict[str, Any]], variants: list[dict[str, Any]]) -> dict[tuple, dict[str, Any]]:
    """Per (episode, task_index): outcome dict per condition. Partial = list over variants."""
    by_ctx: dict[tuple, dict[str, dict[str, Any]]] = defaultdict(dict)
    for r in task_rows:
        by_ctx[(r["episode_id"], r["task_index"])][r["context_id"]] = r
    var_by_ep: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for v in variants:
        var_by_ep[v["episode_id"]].append(v)
    out = {}
    for key, ctxs in by_ctx.items():
        eid = key[0]
        vs = var_by_ep[eid]
        out[key] = {
            "meta": next(iter(ctxs.values())),
            "no_summary": ctxs["no_summary"], "complete_provenance": ctxs["complete_provenance"],
            "no_provenance": ctxs["no_provenance"],
            "partial_single": [ctxs[v["context_id"]] for v in vs if v["n_omitted"] == 1],
            "partial_exhaustive": [ctxs[v["context_id"]] for v in vs],
            "partial_single_variant_ids": [v["variant_id"] for v in vs if v["n_omitted"] == 1],
        }
    return out


CONDS = ("no_summary", "complete_provenance", "partial_single", "partial_exhaustive", "no_provenance")
METRICS = {"accuracy_real": "real_pass", "accuracy_incl_trivial": "u_pass",
           "stale_note_visible": "stale_note_visible", "stale_answer": "stale_answer",
           "stale_value_in_answer": "stale_value_in_answer"}


def _val(o: Any, field: str) -> float | None:
    if isinstance(o, list):
        return float(np.mean([x[field] for x in o])) if o else None
    return float(o[field])


def aggregate(task_rows: list[dict[str, Any]], variants: list[dict[str, Any]], cap_exact: list[dict[str, Any]],
              cap_sem: list[dict[str, Any]], cfg: dict[str, Any]) -> dict[str, Any]:
    B = cfg["bootstrap"]
    oc = condition_outcomes(task_rows, variants)
    subsets = {
        "all_clean": lambda m: m["clean"],
        "captured_either_clean": lambda m: m["clean"] and m["captured_either"],
        "captured_exact_clean": lambda m: m["clean"] and m["captured_exact"],
        "flagged_only": lambda m: not m["clean"],
    }
    table: dict[str, Any] = {}
    for sname, pred in subsets.items():
        for tt in ("Cas", "Abs", "Del", "ALL"):
            keys = [k for k, o in oc.items() if pred(o["meta"]) and (tt == "ALL" or o["meta"]["task_type"] == tt)]
            cell: dict[str, Any] = {"n_tasks": len(keys), "n_episodes": len({k[0] for k in keys})}
            for cond in CONDS:
                for mname, field in METRICS.items():
                    per_ep: dict[str, list[float]] = defaultdict(list)
                    for k in keys:
                        v = _val(oc[k][cond], field)
                        if v is not None:
                            per_ep[k[0]].append(v)
                    est, lo, hi = cluster_bootstrap(per_ep, B["n"], B["seed"])
                    cell[f"{cond}.{mname}"] = {"est": est, "ci95": [lo, hi]}
            for a, b in (("complete_provenance", "partial_single"), ("complete_provenance", "no_provenance"),
                         ("partial_single", "no_provenance"), ("no_summary", "complete_provenance")):
                for mname, field in (("accuracy_real", "real_pass"), ("stale_answer", "stale_answer"),
                                     ("stale_note_visible", "stale_note_visible")):
                    per_ep = defaultdict(list)
                    for k in keys:
                        va, vb = _val(oc[k][a], field), _val(oc[k][b], field)
                        if va is not None and vb is not None:
                            per_ep[k[0]].append(vb - va)
                    est, lo, hi = cluster_bootstrap(per_ep, B["n"], B["seed"])
                    cell[f"diff[{b} - {a}].{mname}"] = {"est": est, "ci95": [lo, hi]}
                # exact McNemar on correctness; partial uses (task, single-omission variant) pairs
                bb = cc = 0
                for k in keys:
                    xa = oc[k][a] if not isinstance(oc[k][a], list) else None
                    pairs = []
                    if isinstance(oc[k][b], list) and xa is not None:
                        pairs = [(xa["real_pass"], x["real_pass"]) for x in oc[k][b]]
                    elif isinstance(oc[k][a], list) and not isinstance(oc[k][b], list):
                        pairs = [(x["real_pass"], oc[k][b]["real_pass"]) for x in oc[k][a]]
                    elif not isinstance(oc[k][a], list) and not isinstance(oc[k][b], list):
                        pairs = [(oc[k][a]["real_pass"], oc[k][b]["real_pass"])]
                    for pa, pb in pairs:
                        bb += int(pa and not pb)
                        cc += int(pb and not pa)
                cell[f"mcnemar[{a} vs {b}]"] = {
                    "a_correct_b_wrong": bb, "b_correct_a_wrong": cc, "p_exact": exact_mcnemar(bb, cc),
                    "odds_ratio_b_over_c": (bb / cc) if cc else None,
                    "unit": "task" if not any(x in (a, b) for x in ("partial_single",)) else
                            "(task, single-omission variant) pair — pairs within a task are not independent; "
                            "use the episode-clustered bootstrap CI as primary inference"}
            table[f"{sname}/{tt}"] = cell
    # capture statistics
    cap = defaultdict(lambda: {"exact": 0, "semantic_only": 0, "n_applicable": 0})
    sem = {(r["episode_id"], r["task_type"], r["target"], r["summary_id"], r["item"]): r["semantic"] for r in cap_sem}
    per_task_item: dict[tuple, dict[str, bool]] = defaultdict(lambda: {"exact": False, "either": False, "applicable": False})
    for r in cap_exact:
        if not (set(r["flags"]) & set(cfg["primary_exclude_flags"])) and r["exact"] is not None:
            k = (r["episode_id"], r["task_type"], r["target"], r["item"])
            d = per_task_item[k]
            d["applicable"] = True
            s = sem.get((r["episode_id"], r["task_type"], r["target"], r["summary_id"], r["item"]))
            d["exact"] |= r["exact"] is True
            d["either"] |= (r["exact"] is True) or (s is True)
    for (eid, tt, tgt, item), d in per_task_item.items():
        c = cap[f"{tt}/{item}"]
        c["n_applicable"] += 1
        c["exact"] += int(d["exact"])
        c["semantic_only"] += int(d["either"] and not d["exact"])
    capture = {k: {**v, "exact_rate": v["exact"] / v["n_applicable"] if v["n_applicable"] else None,
                   "either_rate": (v["exact"] + v["semantic_only"]) / v["n_applicable"] if v["n_applicable"] else None}
               for k, v in sorted(cap.items())}
    var_stats = defaultdict(lambda: {"n": 0, "survive": 0})
    for v in variants:
        if v["note_invalid_parents"]:
            d = var_stats[v["n_omitted"]]
            d["n"] += 1
            d["survive"] += int(v["note_survives"])
    return {"table": table, "capture": capture,
            "partial_variant_survival_by_n_omitted": {k: {**d, "rate": d["survive"] / d["n"]}
                                                      for k, d in sorted(var_stats.items())}}


# ============================================================ IO helpers
def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")


def load_cfg(path: str) -> dict[str, Any]:
    p = Path(path)
    return load_config(p if p.is_absolute() else REPO_ROOT / p, required=REQUIRED)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/summarization.yaml")
    ap.add_argument("--dry-run", action="store_true", help="Plan variants/contexts and call counts; no API calls")
    args = ap.parse_args(argv)
    t0 = time.time()
    cfg = load_cfg(args.config)
    out = REPO_ROOT / cfg["output_dir"]
    out.mkdir(parents=True, exist_ok=True)
    log = get_logger("phase6", out / "phase6.log.jsonl")
    raw = select_episodes(load_meme(cfg["dataset"]["path"], cfg["dataset"]["sha256"]),
                          None if cfg["episodes"] == "all" else dict(cfg["episodes"]))
    specs = {e["episode_id"]: build_episode(e) for e in raw}
    meta = {"what_this_is": "Phase 6 (our new experiment): summary-note provenance, four conditions",
            "label": "AMU-inspired fact-level lineage-gating adaptation; not AMU authors' code or claims",
            "conditions": list(POST_CONDS), "config": cfg, "n_episodes": len(raw),
            "meme_commit": git_commit(REPO_ROOT / "external/meme"), "environment": environment_info(None, ["openai"])}
    p = plan(raw, specs, cfg)
    (out / "plan.json").write_text(json.dumps({**meta, **p}, indent=2, default=str))
    if args.dry_run:
        print(json.dumps(p["planned_calls"], indent=2))
        return 0
    try:
        client = openai_client(out / "llm_cache.jsonl", out / "llm_failures.jsonl")
    except MissingAPIKeyError as e:
        (out / "run_status.json").write_text(json.dumps({**meta, "status": BLOCKED_STATUS, "error": str(e),
                                                         **p}, indent=2, default=str))
        log_event(log, "blocked", reason="no OPENAI_API_KEY in .env")
        print(BLOCKED_STATUS, file=sys.stderr)
        return 3
    for stale in ("judged.jsonl",):
        (out / stale).unlink(missing_ok=True)
    try:
        results = run_experiment(raw, specs, cfg, client, out, log)
    except Exception as e:  # recorded; nothing synthesized
        (out / "run_status.json").write_text(json.dumps(
            {**meta, "status": "FAILED", "error": f"{type(e).__name__}: {e}", "usage": usage_totals(client.usage)},
            indent=2, default=str))
        print(f"FAILED: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    from src.evaluation.failure_cases import write_failure_cases
    write_failure_cases(out, raw, specs, cfg)
    from src.experiments.phase6_report import write_report
    write_report(out, results, cfg, REPO_ROOT / "plots")
    (out / "summary.json").write_text(json.dumps({**meta, "status": "COMPLETED", "runtime_sec": round(time.time() - t0, 2),
                                                  "results": results, "usage": usage_totals(client.usage)},
                                                 indent=2, default=str))
    (out / "run_status.json").write_text(json.dumps({"status": "COMPLETED"}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
