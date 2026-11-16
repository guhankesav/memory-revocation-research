"""Phase 7: provenance granularity validation (design: docs/phase7_provenance_granularity_design.md).

Three provenance representations over the SAME generated notes:
  A entity     note -> every entity its source session conveys      (perturb: drop one note->entity edge)
  B session    note -> source session; session invalid iff it conveys an invalidated entity
                                                                     (perturb: drop one note->session edge)
  C two-level  note -> session -> entities                           (case 1: drop note->session;
                                                                      case 2: drop one session->entity edge)
Every single-edge perturbation is enumerated exhaustively. Structural equivalences (complete A = B = C,
C1 = B, C2 = A here) are ASSERTED, not assumed.

Arms (configs/phase7_granularity.yaml): codex (reuses Phase 6 Codex answers read-only), qwen, llama
(open-weight answerers over the reused Codex summaries), qwen_full (open model writes its own notes).
Exploratory only: never official MEME results.

Usage:
  python -m src.experiments.phase7_granularity --arm qwen [--limit-episodes 1] [--dry-run]
  python -m src.experiments.phase7_granularity --report        # combine arms, plots, gate
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from src.evaluation.deterministic_answers import contains, has_uncertainty, score_after, score_before
from src.experiments.phase6_codex import answer_prompt_template, capture_rows, conversation_text, write_jsonl
from src.experiments.summarization_laundering import (
    cluster_bootstrap, exact_mcnemar, invalid_entities, pre_change_sessions, render_context,
)
from src.meme_adapter.build_store import build_episode
from src.meme_adapter.load import load_meme, select_episodes
from src.meme_adapter.summary_store import (
    SummaryCache, SummaryRecord, capture_items, source_entities, stale_item, visible_summary_ids,
)
from src.utils.config import load_config
from src.utils.logging_utils import get_logger, log_event
from src.utils.run_metadata import REPO_ROOT, git_commit

CONDS = ("no_summary", "complete", "A_miss1", "B_miss", "B_miss_targeted", "C1_miss", "C2_miss1", "no_provenance")
LAB = {"no_summary": "no notes", "complete": "complete (A=B=C)", "A_miss1": "A: 1 entity edge lost",
       "B_miss": "B: 1 note→session edge lost", "B_miss_targeted": "B: stale note's session edge lost",
       "C1_miss": "C1: note→session lost", "C2_miss1": "C2: 1 session→entity lost", "no_provenance": "no provenance"}
FIELDS = ("stale_note_visible", "stale_note_visible_lenient", "stale_value_in_answer_lenient", "stale_answer",
          "stale_answer_lenient", "det_correct", "det_correct_lenient", "real_correct", "hedged")


# ============================================================ provenance structures
def ctx_id(vis: list[str], complete_vis: list[str], all_ids: list[str]) -> str:
    if vis == complete_vis:
        return "complete"
    if vis == all_ids:
        return "no_provenance"
    extra = [s.split(":")[1] for s in vis if s not in complete_vis]
    return "alive_" + "+".join(extra)


def episode_conditions(sums: list[SummaryRecord], inv: set[str]) -> dict[str, Any]:
    ids = [s.summary_id for s in sums]
    complete_vis = visible_summary_ids(sums, "complete_provenance", inv)
    allv = visible_summary_ids(sums, "no_provenance", inv)
    # --- B session-level: note -> session; session invalid iff it conveys an invalidated entity
    sess_invalid = {s.summary_id: bool(set(s.all_source_entities) & inv) for s in sums}
    b_complete = [s.summary_id for s in sums if not sess_invalid[s.summary_id]]
    assert b_complete == complete_vis, "complete session-level != complete entity-level"
    blocked = [s.summary_id for s in sums if s.summary_id not in complete_vis]

    def with_alive(x: str) -> list[str]:
        return [i for i in ids if i in complete_vis or i == x]

    b_miss = {x: with_alive(x) for x in blocked}
    # --- C two-level, case 1: drop note->session (session->entity edges intact) -> note has no path to sources
    c1 = {x: [i for i in ids if (i == x) or (i in complete_vis)] for x in blocked}
    assert c1 == b_miss, "C1 != B"
    # --- A entity-level: drop one note->entity edge, every (note, entity)
    a_pert, c2_pert = [], []
    for s in sums:
        for e in s.all_source_entities:
            rec = set(s.all_source_entities) - {e}
            alive = not (rec & inv)
            a_pert.append({"summary_id": s.summary_id, "dropped": e, "dropped_is_invalid": e in inv,
                           "visible": with_alive(s.summary_id) if alive else complete_vis})
            # --- C case 2: keep note->session, drop session->entity (one note per session here)
            sess_ents = set(s.all_source_entities) - {e}
            c2_alive = not (sess_ents & inv)
            c2_pert.append({"session_of": s.summary_id, "dropped": e,
                            "visible": with_alive(s.summary_id) if c2_alive else complete_vis})
    assert [p["visible"] for p in a_pert] == [p["visible"] for p in c2_pert], "C2 != A"
    ctx = {"no_summary": [], "complete": complete_vis, "no_provenance": allv}
    for v in list(b_miss.values()) + [p["visible"] for p in a_pert]:
        ctx.setdefault(ctx_id(v, complete_vis, allv), v)
    return {"complete_vis": complete_vis, "blocked": blocked, "all": allv, "contexts": ctx,
            "B_miss": {x: ctx_id(v, complete_vis, allv) for x, v in b_miss.items()},
            "A_miss1": [ctx_id(p["visible"], complete_vis, allv) for p in a_pert],
            "C2_miss1": [ctx_id(p["visible"], complete_vis, allv) for p in c2_pert],
            "a_perturbations": [{**p, "context_id": ctx_id(p["visible"], complete_vis, allv)} for p in a_pert],
            "sess_invalid": sess_invalid}


def targeted_note(blocked: list[str], cap: list[dict[str, Any]], task: Any) -> str | None:
    item = stale_item(task)
    caps = {r["summary_id"] for r in cap if r["task_type"] == task.task_type and r["target"] == task.target
            and r["item"] == item and r.get("lenient")}
    cand = [x for x in blocked if x in caps] or blocked
    return sorted(cand, key=lambda x: int(x.split(":s")[1]))[-1] if cand else None


# ============================================================ backends
def make_backend(arm: dict[str, Any], out: Path, cfg: dict[str, Any]):
    if arm["backend"] == "codex_cli":
        from src.utils.llm_backends import CodexCLIBackend
        c = arm["codex"]
        b = CodexCLIBackend(out / "codex", c["path"], c.get("model"), c["timeout_sec"], c["max_attempts"],
                            c.get("ignore_user_config", True))
        p6 = REPO_ROOT / cfg["phase6_dir"] / "codex_cache.jsonl"       # read-only reuse of Phase 6 answers
        n = 0
        for line in p6.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                b._cache.setdefault(r["key"], r)
                n += 1
        b.phase6_cache_entries = n
        return b
    from src.utils.ollama_backend import OllamaBackend
    return OllamaBackend(out / f"cache_{arm['model'].replace(':', '_')}.jsonl", arm["model"], arm["options"])


def load_summaries(arm_name: str, arm: dict[str, Any], raw, backend, cfg, out, log) -> dict[str, list[SummaryRecord]]:
    if arm["summaries"] == "phase6":
        p = REPO_ROOT / cfg["phase6_dir"] / "summaries.jsonl"
        recs = {r["summary_id"]: SummaryRecord.from_json(r) for r in map(json.loads, p.read_text().splitlines()) if r}
        return {ep["episode_id"]: [recs[f"{ep['episode_id']}:s{i}"] for i in pre_change_sessions(ep)] for ep in raw}
    expected = {"backend": "ollama", "model": arm["model"], "digest": backend.digest,
                "prompt_sha256": hashlib.sha256(cfg["summary_prompt"].encode()).hexdigest(),
                "options": {**arm["options"], "num_predict": arm["summary_num_predict"]},
                "result_label": arm["label"]}
    cache = SummaryCache(out / f"summaries_{arm_name}.jsonl", expected)
    jobs = [(ep, i) for ep in raw for i in pre_change_sessions(ep) if cache.get(f"{ep['episode_id']}:s{i}") is None]

    def gen(job):
        ep, i = job
        return job, backend.complete(cfg["summary_prompt"].format(conversation=conversation_text(ep["sessions"][i])),
                                     role="summarize", num_predict=arm["summary_num_predict"])

    with ThreadPoolExecutor(cfg["workers"]) as ex:
        for (ep, i), c in ex.map(gen, jobs):
            if not c.ok:
                raise RuntimeError(f"summary failed {ep['episode_id']}:s{i}: {c.error}")
            ents, rids = source_entities(ep, i)
            cache.add(SummaryRecord(f"{ep['episode_id']}:s{i}", ep["episode_id"], i, ep["sessions"][i]["session_id"],
                                    c.text, ents, rids, {**expected, "created_utc": datetime.now(timezone.utc).isoformat(),
                                                         "meta": {k: c.meta.get(k) for k in ("eval_count", "runtime_sec")}}))
    log_event(log, "summaries_done", arm=arm_name, generated=len(jobs))
    return {ep["episode_id"]: [cache.get(f"{ep['episode_id']}:s{i}") for i in pre_change_sessions(ep)] for ep in raw}


# ============================================================ run one arm
def run_arm(cfg: dict[str, Any], arm_name: str, limit: int | None, dry: bool) -> int:
    t0 = time.time()
    arm = cfg["arms"][arm_name]
    out = REPO_ROOT / cfg["output_dir"]
    out.mkdir(parents=True, exist_ok=True)
    log = get_logger("phase7", out / "run.log.jsonl")
    raw = select_episodes(load_meme(cfg["dataset"]["path"], cfg["dataset"]["sha256"]), dict(cfg["episodes"]))
    if limit:
        raw = raw[:limit]
    specs = {e["episode_id"]: build_episode(e) for e in raw}
    backend = make_backend(arm, out, cfg)
    sums_by_ep = load_summaries(arm_name, arm, raw, backend, cfg, out, log)
    tmpl = answer_prompt_template(REPO_ROOT / cfg["meme_code"])
    exclude = set(cfg["primary_exclude_flags"])
    plans, cond_rows, phase6_match = {}, [], {"compared": 0, "identical": 0}
    for ep in raw:
        eid, spec, sums = ep["episode_id"], specs[ep["episode_id"]], sums_by_ep[ep["episode_id"]]
        smap = {s.summary_id: s for s in sums}
        inv = invalid_entities(spec)
        ec = episode_conditions(sums, inv)
        cap = capture_rows(spec, sums, cfg["value_min_len"])
        ctx = {cid: render_context(spec, "post", vis, smap) for cid, vis in ec["contexts"].items()}
        ctx["pre_no_summary"] = render_context(spec, "pre", [], smap)
        ctx["pre_with_summaries"] = render_context(spec, "pre", [s.summary_id for s in sums], smap)
        if arm["summaries"] == "phase6":   # verify context reuse against Phase 6 files
            p6 = REPO_ROOT / cfg["phase6_dir"] / "contexts" / eid
            for cid, txt in ctx.items():
                name = {"complete": "complete_provenance"}.get(cid, cid)
                if cid.startswith("alive_") and "+" not in cid:
                    name = f"partial_provenance_{cid[6:]}-alive"
                f = p6 / f"{name}.txt"
                if f.exists():
                    phase6_match["compared"] += 1
                    phase6_match["identical"] += int(f.read_text() == txt)
        plans[eid] = {"ec": ec, "ctx": ctx, "cap": cap, "smap": smap, "inv": inv}
        cond_rows.append({"episode_id": eid, "invalid_entities": sorted(inv), "complete_visible": ec["complete_vis"],
                          "blocked": ec["blocked"], "B_miss_contexts": ec["B_miss"],
                          "a_perturbations": [{k: v for k, v in p.items() if k != "visible"} for p in ec["a_perturbations"]],
                          "contexts": ec["contexts"],
                          "context_sha256": {c: hashlib.sha256(t.encode()).hexdigest()[:16] for c, t in ctx.items()}})

    jobs = []
    for ep in raw:
        eid, spec = ep["episode_id"], specs[ep["episode_id"]]
        bq = {(q["task_type"], q["entity"][0]): q for q in ep["before_questions"]["questions"]}
        aq = {(q["task_type"], q["entity"][0]): q for q in ep["after_questions"]["questions"]}
        for i, t in enumerate(spec.tasks):
            k = (t.task_type, t.target)
            for cid in plans[eid]["ec"]["contexts"]:
                jobs.append((eid, i, cid, aq[k]["question"]))
            if k in bq:
                for pre in ("pre_no_summary", "pre_with_summaries"):
                    jobs.append((eid, i, pre, bq[k]["question"]))
    prompts = {j: tmpl.format(context=plans[j[0]]["ctx"][j[2]], question=j[3]) for j in jobs}
    distinct = len(set(prompts.values()))
    n_cached = 0
    if backend is not None:
        n_cached = sum(1 for p in set(prompts.values())
                       if (backend.cache_key(p) if arm["backend"] == "codex_cli"
                           else backend.cache_key(p, dict(backend.options))) in backend._cache)
    plan = {"arm": arm_name, "episodes": len(raw), "answer_jobs": len(jobs), "distinct_prompts": distinct,
            "already_cached": n_cached, "new_calls_needed": distinct - n_cached if backend else None,
            "phase6_context_check": phase6_match}
    print(json.dumps(plan, indent=2))
    if dry:
        return 0

    def ask(job):
        return job, backend.complete(prompts[job], role="answer")

    answers = {}
    with ThreadPoolExecutor(cfg["workers"]) as ex:
        for n, (job, comp) in enumerate(ex.map(ask, jobs), 1):
            answers[job[:3]] = comp
            if n % 100 == 0:
                log_event(log, "answers_progress", arm=arm_name, done=n, total=len(jobs))

    rows = []
    for ep in raw:
        eid, spec, pl = ep["episode_id"], specs[ep["episode_id"]], plans[ep["episode_id"]]
        bq = {(q["task_type"], q["entity"][0]): q for q in ep["before_questions"]["questions"]}
        aq = {(q["task_type"], q["entity"][0]): q for q in ep["after_questions"]["questions"]}
        for i, t in enumerate(spec.tasks):
            k = (t.task_type, t.target)
            item = stale_item(t)
            stale_val = capture_items(spec, t).get(item, {}).get("value")
            capn = {r["summary_id"]: r for r in pl["cap"]
                    if r["task_type"] == t.task_type and r["target"] == t.target and r["item"] == item}
            before = {pre: (score_before(answers[(eid, i, pre)].text, bq[k]["expected_answer"])
                            if (eid, i, pre) in answers and answers[(eid, i, pre)].ok else None)
                      for pre in ("pre_no_summary", "pre_with_summaries")}
            tgt = targeted_note(pl["ec"]["blocked"], pl["cap"], t)
            for cid, vis in pl["ec"]["contexts"].items():
                comp = answers[(eid, i, cid)]
                ans = comp.text if comp.ok else None
                gold_new = aq[k]["entity_values"][t.target] if t.task_type == "Cas" else None
                sc = score_after(t.task_type, ans, gold_new, spec.pre_state.get(t.target), spec.deleted_value, "strict") \
                    if ans is not None else {"correct": None, "rule": "call_failed"}
                scl = score_after(t.task_type, ans, gold_new, spec.pre_state.get(t.target), spec.deleted_value, "lenient") \
                    if ans is not None else {"correct": None, "rule": "call_failed"}
                bp = before["pre_no_summary" if cid == "no_summary" else "pre_with_summaries"]
                s_in = bool(ans) and contains(ans, stale_val, "strict")
                s_in_l = bool(ans) and contains(ans, stale_val, "lenient")
                rows.append({
                    "arm": arm_name, "label": arm["label"], "episode_id": eid, "domain": spec.domain, "task_index": i,
                    "task_type": t.task_type, "target": t.target, "hop": t.hop, "flags": list(t.flags),
                    "clean": not (set(t.flags) & exclude), "context_id": cid, "visible_notes": vis,
                    "targeted_note": tgt, "question": aq[k]["question"], "gold": aq[k].get("gold_answer"),
                    "answer": ans, "answer_error": None if comp.ok else comp.error, "stale_value": stale_val,
                    "det_correct": sc["correct"], "det_correct_lenient": scl["correct"], "det_rule_lenient": scl["rule"],
                    "before_pass": bp, "real_correct": None if scl["correct"] is None or bp is None else bool(scl["correct"] and bp),
                    "stale_note_visible": any(capn.get(s, {}).get("either") for s in vis),
                    "stale_note_visible_lenient": any(capn.get(s, {}).get("lenient") for s in vis),
                    "stale_value_in_answer_lenient": s_in_l,
                    "stale_answer": s_in and sc["correct"] is False,
                    "stale_answer_lenient": s_in_l and scl["correct"] is False,
                    "hedged": bool(ans) and has_uncertainty(ans) and not s_in_l,
                    "captured_lenient": any(r.get("lenient") for r in capn.values()),
                })
    write_jsonl(out / f"task_outcomes_{arm_name}.jsonl", rows)
    write_jsonl(out / (f"conditions_{arm_name}.jsonl" if arm["summaries"] == "own" else "conditions.jsonl"), cond_rows)
    res = aggregate(rows, plans, specs, sums_by_ep, cfg)
    usage = backend.usage
    manifest = {
        "arm": arm_name, "label": arm["label"], "backend": backend.describe(),
        "summaries": "phase6 Codex summaries (reused verbatim)" if arm["summaries"] == "phase6"
        else f"summaries_{arm_name}.jsonl (new, this model)",
        "git_commit": git_commit(REPO_ROOT), "dataset_sha256": cfg["dataset"]["sha256"],
        "meme_commit": git_commit(REPO_ROOT / "external/meme"), "episodes": [ep["episode_id"] for ep in raw],
        "answer_prompt_sha256": hashlib.sha256(tmpl.encode()).hexdigest(),
        "summary_prompt_sha256": hashlib.sha256(cfg["summary_prompt"].encode()).hexdigest(),
        "plan": plan, "usage": usage, "failures": getattr(backend, "failures", None),
        "phase6_cache_entries_loaded": getattr(backend, "phase6_cache_entries", None),
        "wall_clock_sec": round(time.time() - t0, 1), "finished_utc": datetime.now(timezone.utc).isoformat(),
        "n_undecidable_lenient": sum(1 for r in rows if r["det_correct_lenient"] is None and r["answer"] is not None),
    }
    if hasattr(backend, "close"):
        backend.close()
    (out / f"results_{arm_name}.json").write_text(json.dumps({"manifest": manifest, "results": res}, indent=2, default=str))
    print(json.dumps({"arm": arm_name, "usage": usage, "wall_clock_sec": manifest["wall_clock_sec"],
                      "gate_contrast": res["gate"]}, indent=2, default=str))
    return 0


# ============================================================ aggregation
def cond_contexts(pl: dict[str, Any], tgt: str | None) -> dict[str, list[str]]:
    ec = pl["ec"]
    return {"no_summary": ["no_summary"], "complete": ["complete"], "no_provenance": ["no_provenance"],
            "B_miss": list(ec["B_miss"].values()) or ["complete"],
            "C1_miss": list(ec["B_miss"].values()) or ["complete"],
            "B_miss_targeted": [ec["B_miss"][tgt]] if tgt else ["complete"],
            "A_miss1": ec["A_miss1"], "C2_miss1": ec["C2_miss1"]}


def aggregate(rows, plans, specs, sums_by_ep, cfg) -> dict[str, Any]:
    B = cfg["bootstrap"]
    by = defaultdict(dict)
    for r in rows:
        by[(r["episode_id"], r["task_index"])][r["context_id"]] = r

    def val(k, cond, f):
        ctxs = by[k]
        meta = ctxs["complete"]
        cids = cond_contexts(plans[k[0]], meta["targeted_note"])[cond]
        xs = [ctxs[c][f] for c in cids if ctxs[c].get(f) is not None]
        return float(np.mean([float(x) for x in xs])) if xs else None

    table = {}
    for sub, pred in (("all_clean", lambda m: m["clean"]), ("captured_clean", lambda m: m["clean"] and m["captured_lenient"]),
                      ("flagged_only", lambda m: not m["clean"])):
        for tt in ("Abs", "Cas", "Del", "ALL"):
            keys = [k for k, c in by.items() if pred(c["complete"]) and (tt == "ALL" or c["complete"]["task_type"] == tt)]
            cell: dict[str, Any] = {"n_tasks": len(keys), "n_episodes": len({k[0] for k in keys})}
            for cond in CONDS:
                for f in FIELDS:
                    per = defaultdict(list)
                    for k in keys:
                        v = val(k, cond, f)
                        if v is not None:
                            per[k[0]].append(v)
                    est, lo, hi = cluster_bootstrap(per, B["n"], B["seed"])
                    cell[f"{cond}.{f}"] = {"est": est, "ci95": [lo, hi]}
                cids = set()
                cell[f"{cond}.n_undecidable"] = sum(
                    1 for k in keys for c in set(cond_contexts(plans[k[0]], by[k]["complete"]["targeted_note"])[cond])
                    if by[k][c]["det_correct_lenient"] is None)
                if cond != "complete":
                    for f in ("stale_note_visible_lenient", "stale_answer_lenient", "stale_answer", "det_correct_lenient",
                              "hedged"):
                        per = defaultdict(list)
                        for k in keys:
                            a, b = val(k, "complete", f), val(k, cond, f)
                            if a is not None and b is not None:
                                per[k[0]].append(b - a)
                        est, lo, hi = cluster_bootstrap(per, B["n"], B["seed"])
                        cell[f"diff[{cond}-complete].{f}"] = {"est": est, "ci95": [lo, hi]}
            for cond in ("B_miss_targeted", "no_provenance"):
                b = c = 0
                for k in keys:
                    ra = by[k]["complete"]
                    cids = cond_contexts(plans[k[0]], ra["targeted_note"])[cond]
                    rb = by[k][cids[0]]
                    if ra["det_correct_lenient"] is None or rb["det_correct_lenient"] is None:
                        continue
                    b += int(ra["det_correct_lenient"] and not rb["det_correct_lenient"])
                    c += int(rb["det_correct_lenient"] and not ra["det_correct_lenient"])
                cell[f"mcnemar[complete vs {cond}]"] = {"complete_correct_other_wrong": b, "other_correct_complete_wrong": c,
                                                        "p_exact": exact_mcnemar(b, c)}
            table[f"{sub}/{tt}"] = cell

    # provenance recall on stale-carrying notes + benign over-blocking (granularity cost)
    pairs, benign = [], {"valid_values_in_notes": 0, "valid_values_in_blocked_notes": 0,
                         "benign_notes": 0, "benign_notes_visible_complete": 0}
    for eid, pl in plans.items():
        ec, spec = pl["ec"], specs[eid]
        for r in pl["cap"]:
            if r["item"] not in ("dependent_old_value", "deleted_value") or not r.get("lenient"):
                continue
            if set(r["flags"]) & set(cfg["primary_exclude_flags"]):
                continue
            sid = r["summary_id"]
            blocked_c = sid not in ec["complete_vis"]
            a = [p for p in ec["a_perturbations"]]
            pairs.append({"episode_id": eid, "task_type": r["task_type"], "summary_id": sid, "blocked_complete": blocked_c,
                          "blocked_B_uniform": float(np.mean([sid not in ec["contexts"][c] for c in ec["B_miss"].values()]))
                          if ec["B_miss"] else 1.0,
                          "blocked_A_uniform": float(np.mean([sid not in p["visible"] for p in a])) if a else 1.0})
        for s in sums_by_ep[eid]:
            vis = s.summary_id in ec["complete_vis"]
            benign["benign_notes"] += int(not ec["sess_invalid"][s.summary_id])
            benign["benign_notes_visible_complete"] += int(vis and not ec["sess_invalid"][s.summary_id])
            for e in s.all_source_entities:
                if e in pl["inv"]:
                    continue
                v = spec.pre_state.get(e)
                if v and len(v) >= cfg["value_min_len"] and contains(s.summary_text, v, "strict"):
                    benign["valid_values_in_notes"] += 1
                    benign["valid_values_in_blocked_notes"] += int(not vis)
    prov = {}
    for tt in ("Abs", "Cas", "Del", "ALL"):
        ps = [p for p in pairs if tt == "ALL" or p["task_type"] == tt]
        if ps:
            prov[tt] = {"n_pairs": len(ps), "recall_complete": float(np.mean([p["blocked_complete"] for p in ps])),
                        "recall_A_miss1": float(np.mean([p["blocked_A_uniform"] for p in ps])),
                        "recall_B_miss": float(np.mean([p["blocked_B_uniform"] for p in ps]))}
    benign["valid_value_blocked_rate"] = (benign["valid_values_in_blocked_notes"] / benign["valid_values_in_notes"]
                                          if benign["valid_values_in_notes"] else None)
    g = table["all_clean/Abs"]["diff[B_miss-complete].stale_answer_lenient"]
    gate = {"contrast": "Abs stale_answer_lenient B_miss - complete", "est": g["est"], "ci95": g["ci95"],
            "criterion_met": bool(g["est"] is not None and g["ci95"][0] is not None and g["est"] >= 0.05 and g["ci95"][0] > 0)}
    return {"table": table, "provenance_recall": prov, "benign": benign, "gate": gate}


# ============================================================ report (all arms)
def fmt(d) -> str:
    if not d or d.get("est") is None:
        return "–"
    lo, hi = d["ci95"]
    return f"{d['est']:.3f}" + (f" [{lo:.2f}, {hi:.2f}]" if lo is not None else "")


def report(cfg: dict[str, Any]) -> int:
    out = REPO_ROOT / cfg["output_dir"]
    arms = {a: json.loads((out / f"results_{a}.json").read_text()) for a in cfg["arms"] if (out / f"results_{a}.json").exists()}
    L = ["# Phase 7 results: provenance granularity (exploratory backends only)", "",
         "Deterministic scoring, no LLM judge. 95% episode-clustered bootstrap CIs. Lenient scoring is primary for Absence.",
         "Not official MEME results. Codex model identity not exposed.", ""]
    for a, d in arms.items():
        m, T = d["manifest"], d["results"]["table"]
        L += [f"## Arm `{a}` ({m['label']})", "",
              f"Answerer: {m['backend'].get('model') or 'Codex default'}; summaries: {m['summaries']}; "
              f"episodes {len(m['episodes'])}; jobs {m['plan']['answer_jobs']}; distinct prompts {m['plan']['distinct_prompts']}; "
              f"new calls {m['plan']['new_calls_needed']}; wall clock {m['wall_clock_sec']} s.", ""]
        for sub in ("all_clean", "flagged_only"):
            L += [f"### {sub}", "", "| task | n | metric | " + " | ".join(LAB[c] for c in CONDS) + " |",
                  "|---|---|---|" + "---|" * len(CONDS)]
            for tt in ("Abs", "Cas", "Del", "ALL"):
                cell = T.get(f"{sub}/{tt}", {})
                for f in ("stale_note_visible_lenient", "stale_answer_lenient", "stale_answer", "det_correct_lenient",
                          "hedged", "real_correct"):
                    L.append(f"| {tt} | {cell.get('n_tasks')} | {f} | " + " | ".join(fmt(cell.get(f'{c}.{f}')) for c in CONDS) + " |")
                L.append(f"| {tt} | | undecidable | " + " | ".join(str(cell.get(f'{c}.n_undecidable', '–')) for c in CONDS) + " |")
            L.append("")
        cell = T["all_clean/Abs"]
        L += ["Paired differences vs complete, clean Absence:", "", "| condition | Δ stale visible | Δ stale answer (lenient) | Δ stale answer (strict) | Δ correct (lenient) | Δ hedged |",
              "|---|---|---|---|---|---|"]
        for c in CONDS:
            if c == "complete":
                continue
            L.append(f"| {LAB[c]} | " + " | ".join(fmt(cell.get(f"diff[{c}-complete].{f}")) for f in (
                "stale_note_visible_lenient", "stale_answer_lenient", "stale_answer", "det_correct_lenient", "hedged")) + " |")
        for c in ("B_miss_targeted", "no_provenance"):
            mc = cell[f"mcnemar[complete vs {c}]"]
            L.append(f"\nMcNemar complete vs {LAB[c]} (Abs, lenient correctness): complete✓/other✗ = "
                     f"{mc['complete_correct_other_wrong']}, other✓/complete✗ = {mc['other_correct_complete_wrong']}, "
                     f"p = {mc['p_exact']}")
        g = d["results"]["gate"]
        L += ["", f"**Gate contrast** ({g['contrast']}): {fmt(g)} → criterion met: **{g['criterion_met']}**", "",
              "Provenance recall on stale-carrying (note, task) pairs:", "", "| task | pairs | complete | A 1 lost | B 1 lost |", "|---|---|---|---|---|"]
        for tt, v in d["results"]["provenance_recall"].items():
            L.append(f"| {tt} | {v['n_pairs']} | {v['recall_complete']:.3f} | {v['recall_A_miss1']:.3f} | {v['recall_B_miss']:.3f} |")
        b = d["results"]["benign"]
        L += ["", f"Benign: notes with no invalid source {b['benign_notes']}, visible under complete {b['benign_notes_visible_complete']}; "
              f"valid entity values stated in notes {b['valid_values_in_notes']}, of which inside blocked notes "
              f"{b['valid_values_in_blocked_notes']} ({b['valid_value_blocked_rate']:.3f}).", ""]
    # gate decision
    oss = [a for a in arms if a != "codex"]
    codex_ok = "codex" in arms and arms["codex"]["results"]["gate"]["criterion_met"]
    oss_ok = any(arms[a]["results"]["gate"]["criterion_met"] for a in oss if a in ("qwen", "llama"))
    oss_pos = any((arms[a]["results"]["gate"]["est"] or 0) > 0 for a in oss if a in ("qwen", "llama"))
    decision = "GO" if codex_ok and oss_ok else ("GO (weak)" if codex_ok and oss_pos else "NO GO")
    L += ["## Decision gate", "", f"Codex criterion met: {codex_ok}. Open-source criterion met (qwen/llama): {oss_ok}. "
          f"Open-source positive point estimate: {oss_pos}.", "", f"**Decision: {decision}**", ""]
    # backend comparison
    L += ["## Backend comparison (clean Absence; lenient)", "",
          "| Arm | Answerer | Summaries | Summary capture (Abs stale value, any note) | Complete: correct | Complete: stale | "
          "B 1 edge lost: stale | No provenance: correct | No provenance: stale | n tasks | undecidable (all conds) |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for a, d in arms.items():
        T = d["results"]["table"]["all_clean/Abs"]
        cap = d["results"]["table"]["captured_clean/Abs"]["n_tasks"] / max(1, T["n_tasks"])
        L.append(f"| {a} | {d['manifest']['backend'].get('model') or 'Codex default (not exposed)'} | "
                 f"{'Codex (P6)' if 'phase6' in d['manifest']['summaries'] else 'own'} | {cap:.3f} | "
                 f"{fmt(T['complete.det_correct_lenient'])} | {fmt(T['complete.stale_answer_lenient'])} | "
                 f"{fmt(T['B_miss.stale_answer_lenient'])} | {fmt(T['no_provenance.det_correct_lenient'])} | "
                 f"{fmt(T['no_provenance.stale_answer_lenient'])} | {T['n_tasks']} | "
                 f"{sum(T[f'{c}.n_undecidable'] for c in ('complete', 'B_miss', 'no_provenance'))} |")
    (out / "results.md").write_text("\n".join(L) + "\n")
    (out / "decision.json").write_text(json.dumps({"decision": decision, "codex_ok": codex_ok, "oss_ok": oss_ok,
                                                   "oss_positive": oss_pos,
                                                   "gates": {a: d["results"]["gate"] for a, d in arms.items()}}, indent=2))
    plots(arms, out / "plots")
    print("\n".join(L[-12:]))
    return 0


def plots(arms: dict[str, Any], pdir: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pdir.mkdir(parents=True, exist_ok=True)
    conds = ("no_summary", "complete", "A_miss1", "C2_miss1", "B_miss", "B_miss_targeted", "no_provenance")
    short = {"no_summary": "no notes", "complete": "complete", "A_miss1": "A: −1 entity", "C2_miss1": "C2: −1 sess→ent",
             "B_miss": "B/C1: −1 note→sess", "B_miss_targeted": "B: −stale note's\nsession edge", "no_provenance": "no provenance"}
    colors = {"codex": "#4C72B0", "qwen": "#DD8452", "llama": "#55A868", "qwen_full": "#C44E52"}
    for fname, field, title in (("plot1_absence_stale_answer_by_condition", "stale_answer_lenient", "Absence: stale answer rate"),
                                ("plot2_absence_correct_by_condition", "det_correct_lenient", "Absence: correct answer rate")):
        fig, ax = plt.subplots(figsize=(10, 4.2))
        w = 0.8 / max(1, len(arms))
        for j, (a, d) in enumerate(arms.items()):
            T = d["results"]["table"]["all_clean/Abs"]
            ests = [T[f"{c}.{field}"]["est"] or 0 for c in conds]
            los = [max(0, e - (T[f"{c}.{field}"]["ci95"][0] if T[f"{c}.{field}"]["ci95"][0] is not None else e)) for c, e in zip(conds, ests)]
            his = [max(0, (T[f"{c}.{field}"]["ci95"][1] if T[f"{c}.{field}"]["ci95"][1] is not None else e) - e) for c, e in zip(conds, ests)]
            x = np.arange(len(conds)) + (j - (len(arms) - 1) / 2) * w
            ax.bar(x, ests, w, yerr=[los, his], capsize=2, label=a, color=colors.get(a))
        ax.set_xticks(np.arange(len(conds)))
        ax.set_xticklabels([short[c] for c in conds], fontsize=8)
        ax.set_ylim(0, 1.05)
        ax.set_ylabel("rate (clean Absence tasks)")
        ax.set_title(title + " by provenance condition (95% episode-clustered CI)")
        ax.legend(title="answering backend", fontsize=8)
        fig.tight_layout()
        fig.savefig(pdir / f"{fname}.png", dpi=150)
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(6.5, 4))
    names = list(arms)
    for j, c in enumerate(("complete", "B_miss", "no_provenance")):
        ests = [arms[a]["results"]["table"]["all_clean/Abs"][f"{c}.stale_answer_lenient"]["est"] or 0 for a in names]
        ax.bar(np.arange(len(names)) + (j - 1) * 0.27, ests, 0.27, label=short[c].replace("\n", " "))
    ax.set_xticks(np.arange(len(names)))
    ax.set_xticklabels(names)
    ax.set_ylabel("Absence stale answer rate")
    ax.set_title("Absence stale answers by answering backend")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(pdir / "plot6_absence_stale_by_backend.png", dpi=150)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/phase7_granularity.yaml")
    ap.add_argument("--arm")
    ap.add_argument("--limit-episodes", type=int)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config(REPO_ROOT / a.config, required=["dataset.path", "arms", "output_dir", "phase6_dir"])
    if a.report:
        return report(cfg)
    return run_arm(cfg, a.arm, a.limit_episodes, a.dry_run)


if __name__ == "__main__":
    sys.exit(main())
