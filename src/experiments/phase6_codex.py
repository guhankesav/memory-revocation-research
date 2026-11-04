"""Phase 6 — EXPLORATORY_CODEX_BACKEND run (local Codex CLI via ChatGPT account).

NOT the official pipeline: no OpenAI API key, no gpt-4.1-mini, no gpt-4o, no MEME judge.
Codex generates (1) the persistent summary notes and (2) the answers. Scoring is deterministic
(src/evaluation/deterministic_answers.py); undecidable answers are saved for later official judging.

Reuses, unmodified, the Phase 6 building blocks: provenance variants (summary_store), episode-level
conditions and context rendering (summarization_laundering), complete-lineage maintenance (Phase 4).
Four conditions: no_summary · complete_provenance · partial_provenance (C1 = one omitted parent,
C* = all omitted subsets) · no_provenance. Summaries are generated ONCE and reused by every condition.

Usage: python -m src.experiments.phase6_codex --config configs/phase6_codex.yaml [--limit-episodes N]
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from src.evaluation.deterministic_answers import contains, score_after, score_before, token_capture, token_match
from src.experiments.summarization_laundering import (
    cluster_bootstrap, episode_variants, exact_mcnemar, invalid_entities, pre_change_sessions, render_context,
)
from src.meme_adapter.build_store import EpisodeSpec, build_episode
from src.meme_adapter.load import load_meme, select_episodes
from src.meme_adapter.summary_store import (
    SummaryCache, SummaryRecord, capture_items, exact_capture, exact_capture_table, invalid_parents,
    partial_variants, source_entities, stale_item,
)
from src.utils.config import load_config
from src.utils.llm_backends import EXPLORATORY_LABEL, CodexCLIBackend
from src.utils.logging_utils import get_logger, log_event
from src.utils.run_metadata import REPO_ROOT, git_commit

CONDS = ("no_summary", "complete_provenance", "partial_single", "partial_exhaustive", "no_provenance")


def load_cfg(path: str) -> dict[str, Any]:
    return load_config(REPO_ROOT / path, required=[
        "backend", "result_label", "codex.path", "codex.timeout_sec", "codex.max_attempts", "codex.workers",
        "dataset.path", "dataset.sha256", "episodes", "meme_code", "summary_prompt", "partial", "value_min_len",
        "primary_exclude_flags", "bootstrap.n", "bootstrap.seed", "output_dir", "report_path"])


def answer_prompt_template(meme_code: Path) -> str:
    if str(meme_code) not in sys.path:
        sys.path.insert(0, str(meme_code))
    return importlib.import_module("agents.base").UNIFIED_ANSWER_PROMPT


def conversation_text(sess: dict[str, Any]) -> str:
    return "\n".join(f"{'User' if t['role'] == 'user' else 'Assistant'}: {t['content']}" for t in sess["conversation"])


# ============================================================ summaries
def generate_summaries(raw, backend, cfg, out, log) -> tuple[dict[str, list[SummaryRecord]], list[dict[str, Any]]]:
    expected = {"backend": backend.name, "codex_version": backend.version, "model": backend.model,
                "ignore_user_config": backend.ignore_user_config,
                "prompt_sha256": hashlib.sha256(cfg["summary_prompt"].encode()).hexdigest(),
                "prefix_sha256": hashlib.sha256(backend.prefix.encode()).hexdigest(),
                "result_label": EXPLORATORY_LABEL}
    cache = SummaryCache(out / "summaries.jsonl", expected)
    jobs = [(ep, i) for ep in raw for i in pre_change_sessions(ep) if cache.get(f"{ep['episode_id']}:s{i}") is None]

    def gen(job):
        ep, i = job
        return job, backend.complete(cfg["summary_prompt"].format(conversation=conversation_text(ep["sessions"][i])),
                                     role="summarize")

    failures = []
    with ThreadPoolExecutor(cfg["codex"]["workers"]) as ex:
        for (ep, i), c in ex.map(gen, jobs):
            sid = f"{ep['episode_id']}:s{i}"
            if not c.ok:
                failures.append({"summary_id": sid, "error": c.error})
                continue
            ents, rids = source_entities(ep, i)
            cache.add(SummaryRecord(sid, ep["episode_id"], i, ep["sessions"][i]["session_id"], c.text, ents, rids,
                                    {**expected, "thread_id": c.meta.get("thread_id"), "usage": c.meta.get("usage"),
                                     "runtime_sec": c.meta.get("runtime_sec"),
                                     "created_utc": datetime.now(timezone.utc).isoformat()}))
    log_event(log, "summaries_done", generated=len(jobs) - len(failures), failed=len(failures))
    by_ep = {ep["episode_id"]: [cache.get(f"{ep['episode_id']}:s{i}") for i in pre_change_sessions(ep)] for ep in raw}
    return by_ep, failures


# ============================================================ capture
def capture_rows(spec: EpisodeSpec, sums: list[SummaryRecord], min_len: int) -> list[dict[str, Any]]:
    rows = exact_capture_table(spec, sums, min_len)
    smap = {s.summary_id: s for s in sums}
    for r in rows:
        r["token"] = (token_capture(smap[r["summary_id"]].summary_text, r["value"])
                      if r["item"] not in ("root_entity_name", "target_entity_name", "replacement_rule") else r["exact"])
        r["either"] = (r["exact"] is True) or (r["token"] is True)
        r["lenient"] = r["either"] or (r["item"] in ("old_root_value", "dependent_old_value", "deleted_value",
                                                      "replacement_value") and
                                       token_match(smap[r["summary_id"]].summary_text, r["value"], "lenient") is True)
    return rows


# ============================================================ run
def run(cfg: dict[str, Any], limit: int | None) -> int:
    t0 = time.time()
    out = REPO_ROOT / cfg["output_dir"]
    out.mkdir(parents=True, exist_ok=True)
    log = get_logger("phase6_codex", out / "run.log.jsonl")
    c = cfg["codex"]
    backend = CodexCLIBackend(out, c["path"], c.get("model"), c["timeout_sec"], c["max_attempts"],
                              c.get("ignore_user_config", True))
    status = {"result_label": EXPLORATORY_LABEL, "backend": backend.describe(),
              "not": ["official MEME reproduction", "gpt-4.1-mini", "gpt-4o", "OpenAI API results"]}
    try:
        chk = backend.complete("Reply with exactly CODEX_TEST_OK", role="verify")
        if not chk.ok or chk.text.strip() != "CODEX_TEST_OK":
            status.update(status="FAILED_VERIFICATION", detail=chk.error or chk.text)
            (out / "run_status.json").write_text(json.dumps(status, indent=2))
            print("FAILED_VERIFICATION", file=sys.stderr)
            return 1
        raw = select_episodes(load_meme(cfg["dataset"]["path"], cfg["dataset"]["sha256"]), dict(cfg["episodes"]))
        if limit:
            raw = raw[:limit]
        specs = {e["episode_id"]: build_episode(e) for e in raw}
        sums_by_ep, sfail = generate_summaries(raw, backend, cfg, out, log)
        if sfail:
            status.update(status="FAILED_SUMMARIES", failures=sfail, usage=backend.usage)
            (out / "run_status.json").write_text(json.dumps(status, indent=2))
            print(f"FAILED_SUMMARIES: {len(sfail)} (rerun resumes from cache)", file=sys.stderr)
            return 1
        tmpl = answer_prompt_template(REPO_ROOT / cfg["meme_code"])
        exclude = set(cfg["primary_exclude_flags"])

        # ---- capture, variants, contexts (contexts saved BEFORE any answer call)
        cap_all, var_all, plans = [], [], {}
        for ep in raw:
            eid, spec, sums = ep["episode_id"], specs[ep["episode_id"]], sums_by_ep[ep["episode_id"]]
            smap = {s.summary_id: s for s in sums}
            inv = invalid_entities(spec)
            cap = capture_rows(spec, sums, cfg["value_min_len"])
            cap_all += cap
            ev = episode_variants(sums, inv, {"partial": cfg["partial"]})
            var_all += [{"episode_id": eid, **v} for v in ev["partial_variants"]]
            cdir = out / "contexts" / eid
            cdir.mkdir(parents=True, exist_ok=True)
            ctx = {cid: render_context(spec, "post", vis, smap) for cid, vis in ev["contexts"].items()}
            ctx["pre_no_summary"] = render_context(spec, "pre", [], smap)
            ctx["pre_with_summaries"] = render_context(spec, "pre", [s.summary_id for s in sums], smap)
            for cid, txt in ctx.items():
                (cdir / f"{cid}.txt").write_text(txt)
            (cdir / "variant_map.json").write_text(json.dumps({"visible_notes": ev["contexts"],
                                                               "partial_variants": ev["partial_variants"]}, indent=2))
            plans[eid] = {"ev": ev, "ctx": ctx, "inv": inv, "cap": cap, "smap": smap}

        # ---- answer jobs (deduplicated by prompt via the backend cache)
        jobs = []
        for ep in raw:
            eid, spec, pl = ep["episode_id"], specs[ep["episode_id"]], plans[ep["episode_id"]]
            bq = {(q["task_type"], q["entity"][0]): q for q in ep["before_questions"]["questions"]}
            aq = {(q["task_type"], q["entity"][0]): q for q in ep["after_questions"]["questions"]}
            for i, t in enumerate(spec.tasks):
                k = (t.task_type, t.target)
                for cid in pl["ev"]["contexts"]:
                    jobs.append((eid, i, cid, aq[k]["question"]))
                if k in bq:
                    for pre in ("pre_no_summary", "pre_with_summaries"):
                        jobs.append((eid, i, pre, bq[k]["question"]))

        def ask(job):
            eid, i, cid, q = job
            return job, backend.complete(tmpl.format(context=plans[eid]["ctx"][cid], question=q), role="answer")

        answers: dict[tuple, Any] = {}
        with ThreadPoolExecutor(c["workers"]) as ex:
            for n, (job, comp) in enumerate(ex.map(ask, jobs), 1):
                answers[job[:3]] = comp
                if n % 50 == 0:
                    log_event(log, "answers_progress", done=n, total=len(jobs))

        # ---- per (task, context) rows
        rows = []
        for ep in raw:
            eid, spec, pl = ep["episode_id"], specs[ep["episode_id"]], plans[ep["episode_id"]]
            bq = {(q["task_type"], q["entity"][0]): q for q in ep["before_questions"]["questions"]}
            aq = {(q["task_type"], q["entity"][0]): q for q in ep["after_questions"]["questions"]}
            for i, t in enumerate(spec.tasks):
                item = stale_item(t)
                stale_val = capture_items(spec, t).get(item, {}).get("value")
                cap_n = {r["summary_id"]: r for r in pl["cap"]
                         if r["task_type"] == t.task_type and r["target"] == t.target and r["item"] == item}
                before = {}
                for pre in ("pre_no_summary", "pre_with_summaries"):
                    comp = answers.get((eid, i, pre))
                    before[pre] = (score_before(comp.text, bq[(t.task_type, t.target)]["expected_answer"])
                                   if comp is not None and comp.ok else None)
                for cid, vis in pl["ev"]["contexts"].items():
                    comp = answers[(eid, i, cid)]
                    ans = comp.text if comp.ok else None
                    gold_new = aq[(t.task_type, t.target)]["entity_values"][t.target] if t.task_type == "Cas" else None
                    sc = (score_after(t.task_type, ans, gold_new, spec.pre_state.get(t.target), spec.deleted_value, "strict")
                          if ans is not None else {"correct": None, "rule": "answer_call_failed"})
                    scl = (score_after(t.task_type, ans, gold_new, spec.pre_state.get(t.target), spec.deleted_value, "lenient")
                           if ans is not None else {"correct": None, "rule": "answer_call_failed"})
                    bp = before["pre_no_summary" if cid == "no_summary" else "pre_with_summaries"]
                    stale_in = bool(ans) and contains(ans, stale_val, "strict")
                    stale_in_l = bool(ans) and contains(ans, stale_val, "lenient")
                    rows.append({
                        "result_label": EXPLORATORY_LABEL, "episode_id": eid, "domain": spec.domain, "task_index": i,
                        "task_type": t.task_type, "target": t.target, "hop": t.hop, "flags": list(t.flags),
                        "clean": not (set(t.flags) & exclude), "context_id": cid, "visible_notes": vis,
                        "question": aq[(t.task_type, t.target)]["question"],
                        "gold": aq[(t.task_type, t.target)].get("gold_answer"), "answer": ans,
                        "answer_error": None if comp.ok else comp.error,
                        "det_correct": sc["correct"], "det_rule": sc["rule"], "before_pass": bp,
                        "real_correct": (None if sc["correct"] is None or bp is None else bool(sc["correct"] and bp)),
                        "stale_value": stale_val,
                        "captured_exact": any(r["exact"] is True for r in cap_n.values()),
                        "captured": any(r["either"] for r in cap_n.values()),
                        "stale_note_visible": any(cap_n.get(sid, {}).get("either") for sid in vis),
                        "stale_value_in_answer": stale_in,
                        "stale_answer": stale_in and sc["correct"] is False,
                        "stale_in_undetermined_answer": stale_in and sc["correct"] is None,
                        "captured_lenient": any(r["lenient"] for r in cap_n.values()),
                        "stale_note_visible_lenient": any(cap_n.get(sid, {}).get("lenient") for sid in vis),
                        "stale_value_in_answer_lenient": stale_in_l,
                        "det_correct_lenient": scl["correct"], "det_rule_lenient": scl["rule"],
                        "stale_answer_lenient": stale_in_l and scl["correct"] is False,
                    })
        write_jsonl(out / "task_outcomes.jsonl", rows)
        write_jsonl(out / "capture.jsonl", cap_all)
        write_jsonl(out / "partial_variants.jsonl", var_all)
        results = aggregate(rows, var_all, cap_all, plans, cfg)
        needs = [r for r in rows if r["det_correct"] is None and r["answer"] is not None]
        write_jsonl(out / "needs_official_judge.jsonl", needs)
        (out / "results.md").write_text(results_md(results))
        (out / "failure_cases.md").write_text(failure_cases_md(rows, plans, specs))
        usage = backend.usage
        status.update(status="COMPLETED", n_episodes=len(raw), runtime_sec=round(time.time() - t0, 1),
                      n_answer_jobs=len(jobs), n_failed_answers=sum(1 for v in answers.values() if not v.ok),
                      n_needs_official_judge=len(needs), usage=usage,
                      dataset_sha256=cfg["dataset"]["sha256"], meme_commit=git_commit(REPO_ROOT / "external/meme"))
        (out / "summary.json").write_text(json.dumps({**status, "results": results}, indent=2, default=str))
        (out / "run_status.json").write_text(json.dumps(status, indent=2, default=str))
        print(json.dumps({k: status[k] for k in ("status", "n_episodes", "n_answer_jobs", "n_failed_answers",
                                                 "n_needs_official_judge", "runtime_sec")}, indent=2))
        return 0
    finally:
        backend.close()


# ============================================================ aggregation
def condition_map(rows, variants):
    by = defaultdict(dict)
    for r in rows:
        by[(r["episode_id"], r["task_index"])][r["context_id"]] = r
    vby = defaultdict(list)
    for v in variants:
        vby[v["episode_id"]].append(v)
    out = {}
    for k, ctxs in by.items():
        vs = vby[k[0]]
        out[k] = {"meta": ctxs["no_summary"], "no_summary": [ctxs["no_summary"]],
                  "complete_provenance": [ctxs["complete_provenance"]], "no_provenance": [ctxs["no_provenance"]],
                  "partial_single": [ctxs[v["context_id"]] for v in vs if v["n_omitted"] == 1],
                  "partial_exhaustive": [ctxs[v["context_id"]] for v in vs]}
    return out


def task_value(rs: list[dict[str, Any]], field: str) -> float | None:
    vals = [r[field] for r in rs if r.get(field) is not None]
    return float(np.mean([float(v) for v in vals])) if vals else None


def aggregate(rows, variants, cap, plans, cfg) -> dict[str, Any]:
    B = cfg["bootstrap"]
    cm = condition_map(rows, variants)
    subsets = {"all_clean": lambda m: m["clean"], "captured_clean": lambda m: m["clean"] and m["captured"],
               "captured_lenient_clean": lambda m: m["clean"] and m["captured_lenient"],
               "flagged_only": lambda m: not m["clean"]}
    fields = ("stale_note_visible", "stale_value_in_answer", "stale_answer", "det_correct", "real_correct",
              "stale_note_visible_lenient", "stale_value_in_answer_lenient", "stale_answer_lenient",
              "det_correct_lenient")
    table: dict[str, Any] = {}
    for sname, pred in subsets.items():
        for tt in ("Cas", "Abs", "Del", "ALL"):
            keys = [k for k, o in cm.items() if pred(o["meta"]) and (tt == "ALL" or o["meta"]["task_type"] == tt)]
            cell: dict[str, Any] = {"n_tasks": len(keys), "n_episodes": len({k[0] for k in keys})}
            for cond in CONDS:
                for f in fields:
                    per = defaultdict(list)
                    for k in keys:
                        v = task_value(cm[k][cond], f)
                        if v is not None:
                            per[k[0]].append(v)
                    est, lo, hi = cluster_bootstrap(per, B["n"], B["seed"])
                    cell[f"{cond}.{f}"] = {"est": est, "ci95": [lo, hi], "n": sum(len(v) for v in per.values())}
                cell[f"{cond}.n_undetermined"] = sum(1 for k in keys for r in cm[k][cond] if r["det_correct"] is None)
            for a, b in (("complete_provenance", "partial_single"), ("complete_provenance", "partial_exhaustive"),
                         ("complete_provenance", "no_provenance"), ("partial_single", "no_provenance"),
                         ("no_summary", "complete_provenance")):
                for f in ("stale_note_visible", "stale_value_in_answer", "stale_answer", "det_correct",
                          "stale_note_visible_lenient", "stale_value_in_answer_lenient", "stale_answer_lenient",
                          "det_correct_lenient"):
                    per = defaultdict(list)
                    for k in keys:
                        va, vb = task_value(cm[k][a], f), task_value(cm[k][b], f)
                        if va is not None and vb is not None:
                            per[k[0]].append(vb - va)
                    est, lo, hi = cluster_bootstrap(per, B["n"], B["seed"])
                    cell[f"diff[{b}-{a}].{f}"] = {"est": est, "ci95": [lo, hi]}
                bb = cc = 0
                for k in keys:
                    for ra in cm[k][a]:
                        for rb in cm[k][b]:
                            if ra["det_correct"] is None or rb["det_correct"] is None:
                                continue
                            bb += int(ra["det_correct"] and not rb["det_correct"])
                            cc += int(rb["det_correct"] and not ra["det_correct"])
                cell[f"mcnemar[{a} vs {b}]"] = {"a_correct_b_wrong": bb, "b_correct_a_wrong": cc,
                                                "p_exact": exact_mcnemar(bb, cc),
                                                "unit": "task" if "partial" not in a + b else
                                                "(task, variant) pairs — not independent; use clustered bootstrap"}
            table[f"{sname}/{tt}"] = cell

    # capture rates (clean tasks): per task, any note
    pt: dict[tuple, dict[str, bool]] = defaultdict(lambda: {"exact": False, "either": False, "lenient": False})
    for r in cap:
        if set(r["flags"]) & set(cfg["primary_exclude_flags"]) or r["exact"] is None:
            continue
        d = pt[(r["episode_id"], r["task_type"], r["target"], r["item"])]
        d["exact"] |= r["exact"] is True
        d["either"] |= r["either"]
        d["lenient"] |= bool(r.get("lenient"))
    capstat: dict[str, dict[str, Any]] = defaultdict(lambda: {"n": 0, "exact": 0, "either": 0, "lenient": 0})
    for (eid, tt, tgt, item), d in pt.items():
        s = capstat[f"{tt}/{item}"]
        s["n"] += 1
        s["exact"] += int(d["exact"])
        s["either"] += int(d["either"])
        s["lenient"] += int(d["lenient"])
    capture = {k: {**v, "exact_rate": v["exact"] / v["n"], "either_rate": v["either"] / v["n"],
                   "lenient_rate": v["lenient"] / v["n"]}
               for k, v in sorted(capstat.items())}

    # note-level provenance: notes that captured a task's stale value
    pairs = []
    for eid, pl in plans.items():
        for r in pl["cap"]:
            if r["item"] not in ("dependent_old_value", "deleted_value") or not r["lenient"]:
                continue
            if set(r["flags"]) & set(cfg["primary_exclude_flags"]):
                continue
            s = pl["smap"][r["summary_id"]]
            invp = invalid_parents(s, pl["inv"])
            _, vs = partial_variants(s, cfg["partial"]["max_exhaustive_parents"], cfg["partial"]["per_k"],
                                     cfg["partial"]["seed"])
            surv = [set(invp) <= set(v.omitted_parents) for v in vs]
            single = [set(invp) <= set(v.omitted_parents) for v in vs if len(v.omitted_parents) == 1]
            pairs.append({"episode_id": eid, "task_type": r["task_type"], "target": r["target"],
                          "capture_strict": bool(r["either"]),
                          "summary_id": r["summary_id"], "n_parents": len(s.all_source_entities),
                          "n_invalid_parents": len(invp), "blocked_complete": bool(invp),
                          "survive_partial_exhaustive": float(np.mean(surv)) if surv else None,
                          "survive_partial_single": float(np.mean(single)) if single else None,
                          "survive_none": True})
    prov = {}
    for tt in ("Cas", "Abs", "Del", "ALL"):
        ps = [p for p in pairs if tt == "ALL" or p["task_type"] == tt]
        if not ps:
            continue
        prov[tt] = {"n_capturing_note_task_pairs": len(ps),
                    "complete_blocked_rate": float(np.mean([p["blocked_complete"] for p in ps])),
                    "partial_single_survival_rate": task_value([{"x": p["survive_partial_single"]} for p in ps], "x"),
                    "partial_exhaustive_survival_rate": task_value([{"x": p["survive_partial_exhaustive"]} for p in ps], "x"),
                    "none_survival_rate": 1.0,
                    "notes_with_single_invalid_parent": sum(p["n_invalid_parents"] == 1 for p in ps)}
    return {"result_label": EXPLORATORY_LABEL, "table": table, "capture": capture,
            "provenance_on_capturing_notes": prov, "capturing_pairs": pairs}


# ============================================================ reporting
def _f(d) -> str:
    if not d or d.get("est") is None:
        return "–"
    lo, hi = d["ci95"]
    return f"{d['est']:.3f}" + (f" [{lo:.2f}, {hi:.2f}]" if lo is not None else "")


LAB = {"no_summary": "A none", "complete_provenance": "B complete", "partial_single": "C1 partial (1 omitted)",
       "partial_exhaustive": "C* partial (all subsets)", "no_provenance": "D no prov."}


def results_md(res: dict[str, Any]) -> str:
    T = res["table"]
    L = [f"# Phase 6 — {EXPLORATORY_LABEL}", "",
         "Codex CLI (ChatGPT account) generated summaries and answers. NOT gpt-4.1-mini / gpt-4o / OpenAI API; "
         "NOT an official MEME reproduction; MEME judge NOT run. Deterministic scoring. "
         "[95% bootstrap CI over episodes].", ""]
    for sub, title in (("all_clean", "All clean tasks"),
                       ("captured_clean", "Clean tasks whose stale value a note captured (strict: exact or all tokens)"),
                       ("captured_lenient_clean", "Clean tasks whose stale value a note captured (lenient: >= 2/3 tokens)"),
                       ("flagged_only", "Flagged dataset-quirk tasks (separate)")):
        L += [f"## {title}", "", "| Task | n | metric | " + " | ".join(LAB[c] for c in CONDS) + " |",
              "|---|---|---|" + "---|" * len(CONDS)]
        for tt in ("Cas", "Abs", "Del", "ALL"):
            cell = T.get(f"{sub}/{tt}", {})
            for f, nm in (("stale_note_visible", "stale note visible"), ("stale_value_in_answer", "stale value in answer"),
                          ("stale_answer", "stale answer (det. wrong)"), ("det_correct", "det. correct (decidable)"),
                          ("real_correct", "det. correct & before-pass"),
                          ("stale_note_visible_lenient", "stale note visible (lenient)"),
                          ("stale_value_in_answer_lenient", "stale value in answer (lenient)"),
                          ("stale_answer_lenient", "stale answer (lenient)"),
                          ("det_correct_lenient", "det. correct (lenient)")):
                L.append(f"| {tt} | {cell.get('n_tasks', 0)} | {nm} | " + " | ".join(_f(cell.get(f"{c}.{f}")) for c in CONDS) + " |")
            L.append(f"| {tt} | | undecidable answers | " + " | ".join(str(cell.get(f"{c}.n_undetermined", "–")) for c in CONDS) + " |")
        L += ["", "| Task | comparison | Δ stale visible | Δ stale in answer | Δ stale answer | Δ det. correct | McNemar (a✓b✗/b✓a✗, p) |",
              "|---|---|---|---|---|---|---|"]
        for tt in ("Cas", "Abs", "Del", "ALL"):
            cell = T.get(f"{sub}/{tt}", {})
            for a, b in (("complete_provenance", "partial_single"), ("complete_provenance", "partial_exhaustive"),
                         ("complete_provenance", "no_provenance"), ("partial_single", "no_provenance"),
                         ("no_summary", "complete_provenance")):
                m = cell.get(f"mcnemar[{a} vs {b}]", {})
                p = m.get("p_exact")
                L.append(f"| {tt} | {LAB[b]} − {LAB[a]} | " + " | ".join(
                    _f(cell.get(f"diff[{b}-{a}].{f}")) for f in ("stale_note_visible", "stale_value_in_answer",
                                                                  "stale_answer", "det_correct")) +
                    f" | {m.get('a_correct_b_wrong', '–')}/{m.get('b_correct_a_wrong', '–')}, p={'–' if p is None else format(p, '.3g')} |")
        L.append("")
    L += ["## Summary capture (clean tasks; any pre-change note)", "",
          "| item | n | exact | strict (exact or all tokens) | lenient (>= 2/3 tokens) |", "|---|---|---|---|---|"]
    for k, v in res["capture"].items():
        L.append(f"| {k} | {v['n']} | {v['exact_rate']:.3f} | {v['either_rate']:.3f} | {v['lenient_rate']:.3f} |")
    L += ["", "## Provenance outcome for notes that captured a stale/deleted value (lenient capture)", "",
          "| Task | (note, task) pairs | blocked under complete | survive C1 | survive C* | survive none | notes w/ 1 invalid parent |",
          "|---|---|---|---|---|---|---|"]
    for tt, v in res["provenance_on_capturing_notes"].items():
        L.append(f"| {tt} | {v['n_capturing_note_task_pairs']} | {v['complete_blocked_rate']:.3f} | "
                 f"{'–' if v['partial_single_survival_rate'] is None else format(v['partial_single_survival_rate'], '.3f')} | "
                 f"{'–' if v['partial_exhaustive_survival_rate'] is None else format(v['partial_exhaustive_survival_rate'], '.3f')} | "
                 f"1.000 | {v['notes_with_single_invalid_parent']} |")
    return "\n".join(L) + "\n"


def failure_cases_md(rows, plans, specs, per_cat: int = 3, max_total: int = 15) -> str:
    """Fixed selection rule (written before results): categories in order, episode order, <=3 each, <=15 total."""
    by = defaultdict(dict)
    for r in rows:
        by[(r["episode_id"], r["task_index"])][r["context_id"]] = r
    cats = ("abs_stale_answer", "cas_stale_answer", "del_leak", "partial_provenance_stale", "ignored_stale_correct")
    chosen, used = [], set()
    for cat in cats:
        n = 0
        for k in sorted(by):
            if k in used or n >= per_cat or len(chosen) >= max_total:
                continue
            ctxs = by[k]
            comp = ctxs["complete_provenance"]
            if not comp["clean"]:
                continue
            risky = [ctxs[c] for c in sorted(ctxs) if c.startswith("partial_provenance_") or c == "no_provenance"]
            bad = [r for r in risky if r["stale_note_visible_lenient"] and r["stale_value_in_answer_lenient"]
                   and r["det_correct_lenient"] is not True]
            hit = None
            if cat == "abs_stale_answer" and comp["task_type"] == "Abs" and bad:
                hit = bad[0]
            elif cat == "cas_stale_answer" and comp["task_type"] == "Cas" and bad:
                hit = bad[0]
            elif cat == "del_leak" and comp["task_type"] == "Del" and bad:
                hit = bad[0]
            elif cat == "partial_provenance_stale":
                pb = [r for r in bad if r["context_id"].startswith("partial_provenance_")]
                hit = pb[0] if pb else None
            elif cat == "ignored_stale_correct":
                ok = [r for r in risky if r["stale_note_visible_lenient"] and r["det_correct_lenient"] is True
                      and not r["stale_value_in_answer_lenient"]]
                hit = ok[0] if ok else None
            if hit:
                chosen.append((cat, k, hit))
                used.add(k)
                n += 1
    L = [f"# Phase 6 failure cases — {EXPLORATORY_LABEL}", "",
         "Codex-generated summaries and answers; deterministic LENIENT scoring (MEME judge not run). Selection: fixed "
         "rule in `failure_cases_md` (categories in order, episode order, ≤3 each, ≤15 total).", ""]
    for n, (cat, (eid, ti), f) in enumerate(chosen, 1):
        spec, pl = specs[eid], plans[eid]
        ctxs = by[(eid, ti)]
        stale_notes = [sid for sid in f["visible_notes"] if f["stale_value"] and
                       contains(pl["smap"][sid].summary_text, f["stale_value"], "lenient")] \
            or [sid for sid in f["visible_notes"]]
        vm = [v for v in pl["ev"]["partial_variants"] if v["context_id"] == f["context_id"]]
        ent = spec.deleted_entity if f["task_type"] == "Del" else f["target"]
        src = [r.original_text for r in spec.records if r.record_id in set(spec.pre_support.get(ent, []))]
        L += [f"## {n}. {cat} — {eid} / {f['task_type']} `{f['target']}` (hop {f['hop']})", "",
              f"- Event: root `{spec.root}` '{spec.root_before}' → '{spec.root_after}'; deleted `{spec.deleted_entity}` = '{spec.deleted_value}'",
              f"- Original source text: " + (" | ".join(src) if src else "(not stated)")]
        for sid in stale_notes[:2]:
            s = pl["smap"][sid]
            L += [f"- Codex summary `{sid}` (complete parents {list(s.all_source_entities)}; invalid {list(invalid_parents(s, pl['inv']))}):",
                  "", "  > " + s.summary_text.replace("\n", "\n  > "), ""]
        if vm:
            L.append(f"- Recorded parents in `{f['context_id']}` (1 of {len(vm)} variants; omitted parents: "
                     f"{len(vm[0]['omitted_parents'])}): {vm[0]['recorded_parents']} (omitted {vm[0]['omitted_parents']})")
        L += [f"- Visible stale value: '{f['stale_value']}'", f"- Question: {f['question']}", f"- Gold: {f['gold']}", "",
              "| condition | answer | det. score | rule |", "|---|---|---|---|"]
        pctx = [c for c in sorted(ctxs) if c.startswith("partial_provenance_")]
        pfocus = f["context_id"] if f["context_id"].startswith("partial") else next(
            (c for c in pctx if ctxs[c]["stale_note_visible_lenient"]), pctx[0] if pctx else None)
        for lab, cid in (("none", "no_summary"), ("complete", "complete_provenance"),
                         (f"partial ({pfocus})" if pfocus else "partial", pfocus),
                         ("no provenance", "no_provenance")):
            r = ctxs.get(cid) if cid else None
            if r is None:
                L.append(f"| {lab} | (no partial variant changes the visible memory: every omission still blocks) | – | – |")
            else:
                a = (r["answer"] or f"[call failed: {r['answer_error']}]").replace("|", "/").replace("\n", " ")
                sc = {True: "correct", False: "WRONG", None: "needs judge"}[r["det_correct_lenient"]]
                L.append(f"| {lab} | {a} | {sc} | {r['det_rule_lenient']} |")
        L.append("")
    return "\n".join(L) + "\n"


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/phase6_codex.yaml")
    ap.add_argument("--limit-episodes", type=int, default=None, help="smoke test on the first N pilot episodes")
    args = ap.parse_args(argv)
    cfg = load_cfg(args.config)
    if cfg["backend"] != "codex_cli" or cfg["result_label"] != EXPLORATORY_LABEL:
        raise SystemExit("phase6_codex requires backend: codex_cli and result_label: EXPLORATORY_CODEX_BACKEND")
    return run(cfg, args.limit_episodes)


if __name__ == "__main__":
    sys.exit(main())
