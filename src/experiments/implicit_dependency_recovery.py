"""Part 2: ImplicitDependencyRecovery (IDR), first interpretable baseline.
Design (pre-registered): docs/implicit_dependency_recovery_design.md

Given a change event and generated notes with incomplete provenance, score each note for hidden dependency on the
changed/revoked source with four logged signals, flag notes with score >= tau, and BLOCK flagged notes.
Ground truth (session conveys an invalidated entity) is used ONLY in evaluation functions (prefixed `eval_`).

Usage:
  python -m src.experiments.implicit_dependency_recovery --signals            # deterministic part (embeddings only)
  python -m src.experiments.implicit_dependency_recovery --behaviour qwen [--dry-run] [--op-only]
  python -m src.experiments.implicit_dependency_recovery --report
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from src.evaluation.deterministic_answers import contains, score_after
from src.experiments.phase6_codex import answer_prompt_template, capture_rows, conversation_text, write_jsonl
from src.experiments.phase7_granularity import episode_conditions, make_backend, load_summaries
from src.experiments.summarization_laundering import (
    cluster_bootstrap, exact_mcnemar, invalid_entities, pre_change_sessions, render_context,
)
from src.meme_adapter.build_store import build_episode
from src.meme_adapter.load import load_meme, select_episodes
from src.meme_adapter.summary_store import capture_items, entity_phrase, stale_item
from src.utils.config import load_config
from src.utils.logging_utils import get_logger, log_event
from src.utils.ollama_backend import OllamaEmbedder
from src.utils.run_metadata import REPO_ROOT, git_commit

OUT = REPO_ROOT / "results/implicit_dependency_recovery"
DEV = {f"pl_{i:03d}" for i in range(1, 6)} | {f"sw_{i:03d}" for i in range(1, 6)}
GRID = [round(x, 2) for x in np.arange(0, 1.0001, 0.05)]
CUES = re.compile(
    r"\bdepend\w*|\bdetermined by\b|\bbecause\b|\bbased on\b|\bdue to\b|\bcaused by\b|\blinked to\b|\btied to\b|"
    r"\bassociated with\b|\bas a result\b|\bif\b.*\bchang\w*|\b(may|might|will|could) change\b|\bwhen\b.*\bchang\w*|"
    r"\bin case\b|\bconditional\w*|\bplans? to\b.*\bif\b", re.I)
EMB_PREFIX = "clustering: "


# ============================================================ recovery (no ground truth here)
def recovery_inputs(spec, mode: str) -> list[tuple[str, str]]:
    """(entity phrase, old value) of facts the change invalidates, as the maintained store knows them.
    mode 'full': every invalidated structured fact; 'root': only the updated root and the deleted entity."""
    inv = invalid_entities(spec)   # computed by the structured store's own (complete) lineage, not note provenance
    ents = sorted(inv) if mode == "full" else [spec.root, spec.deleted_entity]
    out = []
    for e in ents:
        v = spec.root_before if e == spec.root else spec.deleted_value if e == spec.deleted_entity else spec.pre_state.get(e)
        out.append((entity_phrase(e), v or ""))
    return out


def note_lines(text: str) -> list[str]:
    return [l.strip(" -*\t") for l in text.splitlines() if l.strip(" -*\t")] or [text]


def signals(note: str, facts: list[tuple[str, str]], transcripts: list[str], emb: OllamaEmbedder) -> dict[str, Any]:
    vals = [v for _, v in facts if v and len(v) >= 4]
    phrases = [p for p, _ in facts]
    s1 = 1.0 if any(contains(note, v, "strict") for v in vals) else (
        0.5 if any(contains(note, p, "exact") for p in phrases) else 0.0)
    lines = note_lines(note)
    cue_lines = [l for l in lines if CUES.search(l)]
    s2 = 1.0 if any(any(contains(l, v, "strict") for v in vals) or any(contains(l, p, "exact") for p in phrases)
                    for l in cue_lines) else (0.5 if cue_lines else 0.0)
    nv = np.array(emb.embed([EMB_PREFIX + note]))[0]
    tv = np.array(emb.embed([EMB_PREFIX + t for t in transcripts]))
    sims = tv @ nv / (np.linalg.norm(tv, axis=1) * np.linalg.norm(nv))
    att = int(np.argmax(sims))
    s3 = 1.0 if any(contains(transcripts[att], v, "strict") for v in vals) else 0.0
    lv = np.array(emb.embed([EMB_PREFIX + l for l in lines]))
    fv = np.array(emb.embed([EMB_PREFIX + f"{p}: {v}" for p, v in facts]))
    cos = (lv / np.linalg.norm(lv, axis=1, keepdims=True)) @ (fv / np.linalg.norm(fv, axis=1, keepdims=True)).T
    s4 = float(cos.max())
    return {"S1": s1, "S2": s2, "S3": s3, "S4": round(s4, 4), "score": round((s1 + s2 + s3 + s4) / 4, 4),
            "attributed_session": att, "cue_lines": cue_lines[:3]}


def flagged(rows: list[dict[str, Any]], tau: float, key: str = "score") -> set[str]:
    return {r["summary_id"] for r in rows if r[key] >= tau}


# ============================================================ setup
def setup(cfg):
    raw = select_episodes(load_meme(cfg["dataset"]["path"], cfg["dataset"]["sha256"]), dict(cfg["episodes"]))
    specs = {e["episode_id"]: build_episode(e) for e in raw}
    sums = load_summaries("codex", cfg["arms"]["codex"], raw, None, cfg, OUT, None)
    return raw, specs, sums


def run_signals(cfg) -> int:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    raw, specs, sums = setup(cfg)
    emb = OllamaEmbedder(OUT / "embedding_cache.jsonl", "nomic-embed-text")
    rows = []
    for ep in raw:
        eid, spec = ep["episode_id"], specs[ep["episode_id"]]
        transcripts = [conversation_text(ep["sessions"][i]) for i in pre_change_sessions(ep)]
        for mode in ("full", "root"):
            facts = recovery_inputs(spec, mode)
            for s in sums[eid]:
                sg = signals(s.summary_text, facts, transcripts, emb)
                rows.append({"episode_id": eid, "split": "dev" if eid in DEV else "eval", "mode": mode,
                             "summary_id": s.summary_id, "session_index": s.session_index, **sg})
    # ---- evaluation labels attached AFTER scoring
    inv_by = {eid: invalid_entities(specs[eid]) for eid in specs}
    smap = {s.summary_id: s for v in sums.values() for s in v}
    caps = {}
    for ep in raw:
        eid = ep["episode_id"]
        for r in capture_rows(specs[eid], sums[eid], cfg["value_min_len"]):
            if r["item"] in ("dependent_old_value", "deleted_value") and r.get("lenient") and \
                    not (set(r["flags"]) & set(cfg["primary_exclude_flags"])):
                caps.setdefault(r["summary_id"], []).append(f"{r['task_type']}:{r['target']}")
    for r in rows:
        s = smap[r["summary_id"]]
        r["eval_dep_truth"] = bool(set(s.all_source_entities) & inv_by[r["episode_id"]])
        r["eval_stale_carrying"] = r["summary_id"] in caps
        r["eval_stale_tasks"] = caps.get(r["summary_id"], [])
        r["eval_attribution_correct"] = r["attributed_session"] == s.session_index
    write_jsonl(OUT / "note_signals.jsonl", rows)
    meta = {"embedding_model": emb.info, "embedding_prefix": EMB_PREFIX, "embed_http_calls": emb.calls,
            "llm_calls": 0, "wall_clock_sec": round(time.time() - t0, 1), "git_commit": git_commit(REPO_ROOT),
            "dataset_sha256": cfg["dataset"]["sha256"], "summaries": "Phase 6 Codex summaries (reused)",
            "dev_episodes": sorted(DEV), "grid": GRID}
    (OUT / "signals_manifest.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2, default=str))
    return 0


# ============================================================ classification evaluation
def prf(rows, flags, truth="eval_dep_truth"):
    tp = sum(1 for r in rows if r["summary_id"] in flags and r[truth])
    fp = sum(1 for r in rows if r["summary_id"] in flags and not r[truth])
    fn = sum(1 for r in rows if r["summary_id"] not in flags and r[truth])
    tn = sum(1 for r in rows if r["summary_id"] not in flags and not r[truth])
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "recall": tp / (tp + fn) if tp + fn else None,
            "precision": tp / (tp + fp) if tp + fp else None, "fbr": fp / (fp + tn) if fp + tn else None}


def classification(sig) -> dict[str, Any]:
    out = {}
    methods = {"IDR": "score", "S1": "S1", "S2": "S2", "S3": "S3", "S4": "S4"}
    for mode in ("full", "root"):
        for split in ("dev", "eval", "all"):
            rs = [r for r in sig if r["mode"] == mode and (split == "all" or r["split"] == split)]
            for m, key in methods.items():
                grid = GRID if m in ("IDR", "S4") else [0.5, 1.0]
                for tau in grid:
                    fl = flagged(rs, tau, key)
                    out[f"{mode}/{split}/{m}/{tau}"] = {**prf(rs, fl), "stale_recall": prf(rs, fl, "eval_stale_carrying")["recall"]}
    return out


def operating_tau(cls) -> float:
    ok = [t for t in GRID if (cls[f"full/dev/IDR/{t}"]["recall"] or 0) >= 0.95]
    return max(ok) if ok else 0.0


# ============================================================ behaviour
def scenario_visible(ec, sig_ep: list[dict[str, Any]], tau: float | None) -> dict[str, list[str]]:
    """Visible notes per scenario. tau None = no recovery. Key 'B1:<note>' or 'D'."""
    fl = flagged(sig_ep, tau) if tau is not None else set()
    allv = ec["all"]
    out = {f"B1:{x}": [i for i in allv if (i in ec["complete_vis"] or i == x) and i not in fl] for x in ec["blocked"]}
    out["D"] = [i for i in allv if i not in fl]
    out["complete"] = ec["complete_vis"]
    return out


def run_behaviour(cfg, arm_name: str, dry: bool, op_only: bool) -> int:
    t0 = time.time()
    raw, specs, sums = setup(cfg)
    sig = [json.loads(l) for l in (OUT / "note_signals.jsonl").read_text().splitlines()]
    cls = classification(sig)
    tau_op = operating_tau(cls)
    taus = [tau_op] if op_only else sorted(set([tau_op] + [round(x, 1) for x in np.arange(0, 1.0001, 0.1)]))
    arm = cfg["arms"][arm_name]
    p7 = REPO_ROOT / cfg["output_dir"]
    backend = make_backend(arm, p7, cfg)       # shares the Phase 7 caches: identical prompts are not re-sent
    tmpl = answer_prompt_template(REPO_ROOT / cfg["meme_code"])
    plans, jobs, prompts = {}, [], {}
    for ep in raw:
        eid, spec = ep["episode_id"], specs[ep["episode_id"]]
        smap = {s.summary_id: s for s in sums[eid]}
        ec = episode_conditions(sums[eid], invalid_entities(spec))
        se = [r for r in sig if r["episode_id"] == eid and r["mode"] == "full"]
        vis = {(sc, tau): v for tau in [None] + taus for sc, v in scenario_visible(ec, se, tau).items()}
        distinct = {tuple(v) for v in vis.values()}
        ctx = {v: render_context(spec, "post", list(v), smap) for v in distinct}
        aq = {(q["task_type"], q["entity"][0]): q for q in ep["after_questions"]["questions"]}
        plans[eid] = {"vis": vis, "ctx": ctx, "aq": aq, "ec": ec, "cap": capture_rows(spec, sums[eid], cfg["value_min_len"])}
        for i, t in enumerate(spec.tasks):
            for v in distinct:
                j = (eid, i, v)
                jobs.append(j)
                prompts[j] = tmpl.format(context=ctx[v], question=aq[(t.task_type, t.target)]["question"])
    keyf = (lambda p: backend.cache_key(p)) if arm["backend"] == "codex_cli" else (lambda p: backend.cache_key(p, dict(backend.options)))
    distinct_p = set(prompts.values())
    new = sum(1 for p in distinct_p if keyf(p) not in backend._cache)
    plan = {"arm": arm_name, "tau_op": tau_op, "taus": taus, "jobs": len(jobs), "distinct_prompts": len(distinct_p),
            "new_calls_needed": new}
    print(json.dumps(plan, indent=2))
    if dry:
        return 0
    with ThreadPoolExecutor(cfg["workers"]) as ex:
        answers = dict(ex.map(lambda j: (j, backend.complete(prompts[j], role="answer")), jobs))
    rows = []
    exclude = set(cfg["primary_exclude_flags"])
    for ep in raw:
        eid, spec, pl = ep["episode_id"], specs[ep["episode_id"]], plans[ep["episode_id"]]
        for i, t in enumerate(spec.tasks):
            q = pl["aq"][(t.task_type, t.target)]
            item = stale_item(t)
            stale_val = capture_items(spec, t).get(item, {}).get("value")
            capn = {r["summary_id"]: r for r in pl["cap"] if r["task_type"] == t.task_type and r["target"] == t.target
                    and r["item"] == item}
            for (sc, tau), v in pl["vis"].items():
                comp = answers[(eid, i, tuple(v))]
                ans = comp.text if comp.ok else None
                gold_new = q["entity_values"][t.target] if t.task_type == "Cas" else None
                scl = score_after(t.task_type, ans, gold_new, spec.pre_state.get(t.target), spec.deleted_value, "lenient") \
                    if ans is not None else {"correct": None}
                sin = bool(ans) and contains(ans, stale_val, "lenient")
                rows.append({"arm": arm_name, "episode_id": eid, "split": "dev" if eid in DEV else "eval", "task_index": i,
                             "task_type": t.task_type, "target": t.target, "clean": not (set(t.flags) & exclude),
                             "scenario": sc, "tau": tau, "visible": v, "answer": ans, "gold": q.get("gold_answer"),
                             "stale_value": stale_val, "correct": scl["correct"],
                             "stale_visible": any(capn.get(s, {}).get("lenient") for s in v),
                             "stale_answer": sin and scl["correct"] is False})
    write_jsonl(OUT / f"behaviour_{arm_name}.jsonl", rows)
    man = {"plan": plan, "backend": backend.describe(), "usage": backend.usage, "wall_clock_sec": round(time.time() - t0, 1),
           "git_commit": git_commit(REPO_ROOT)}
    if hasattr(backend, "close"):
        backend.close()
    (OUT / f"behaviour_manifest_{arm_name}.json").write_text(json.dumps(man, indent=2, default=str))
    print(json.dumps({k: man[k] for k in ("usage", "wall_clock_sec")}, indent=2, default=str))
    return 0


def behaviour_metrics(rows, B, split: str) -> dict[str, Any]:
    """Per (scenario family, tau): B1 averaged uniformly over orphaned notes, as Phase 7 B_miss."""
    out = {}
    taus = sorted({r["tau"] for r in rows if r["tau"] is not None})
    for tt in ("Abs", "Cas", "Del", "ALL"):
        rs = [r for r in rows if r["clean"] and (tt == "ALL" or r["task_type"] == tt) and (split == "all" or r["split"] == split)]
        by = defaultdict(lambda: defaultdict(list))
        for r in rs:
            fam = "B1" if r["scenario"].startswith("B1") else r["scenario"]
            by[(r["episode_id"], r["task_index"])][(fam, r["tau"])].append(r)
        for fam in ("B1", "D", "complete"):
            for tau in [None] + taus:
                if fam == "complete" and tau is not None:
                    continue
                for f in ("stale_answer", "correct", "stale_visible"):
                    per, diff = defaultdict(list), defaultdict(list)
                    for k, d in by.items():
                        xs = [float(r[f]) for r in d.get((fam, tau), []) if r[f] is not None]
                        if not xs:
                            continue
                        per[k[0]].append(float(np.mean(xs)))
                        base = [float(r[f]) for r in d.get((fam, None), []) if r[f] is not None]
                        if tau is not None and base:
                            diff[k[0]].append(float(np.mean(xs)) - float(np.mean(base)))
                    est, lo, hi = cluster_bootstrap(per, B["n"], B["seed"])
                    out[f"{tt}/{fam}/{tau}/{f}"] = {"est": est, "ci95": [lo, hi], "n": sum(len(v) for v in per.values())}
                    if tau is not None:
                        e2, l2, h2 = cluster_bootstrap(diff, B["n"], B["seed"])
                        out[f"{tt}/{fam}/{tau}/diff_vs_norecovery/{f}"] = {"est": e2, "ci95": [l2, h2]}
    return out


# ============================================================ report
def f3(x) -> str:
    return "–" if x is None else f"{x:.3f}"


def fci(d) -> str:
    if not d or d.get("est") is None:
        return "–"
    lo, hi = d["ci95"]
    return f"{d['est']:.3f}" + (f" [{lo:.2f}, {hi:.2f}]" if lo is not None else "")


def mcnemar_D(rows, tau) -> dict[str, Any]:
    by = defaultdict(dict)
    for r in rows:
        if r["clean"] and r["task_type"] == "Abs" and r["scenario"] == "D" and r["tau"] in (None, tau):
            by[(r["episode_id"], r["task_index"])][r["tau"]] = r["correct"]
    b = sum(1 for d in by.values() if d.get(None) is True and d.get(tau) is False)
    c = sum(1 for d in by.values() if d.get(None) is False and d.get(tau) is True)
    return {"norecovery_correct_recovery_wrong": b, "recovery_correct_norecovery_wrong": c, "p_exact": exact_mcnemar(b, c)}


def report(cfg) -> int:
    sig = [json.loads(l) for l in (OUT / "note_signals.jsonl").read_text().splitlines()]
    cls = classification(sig)
    tau = operating_tau(cls)
    B = cfg["bootstrap"]
    L = ["# ImplicitDependencyRecovery (IDR): results (exploratory)", "",
         "Recovery is deterministic: 4 signals, equal weights, embeddings from nomic-embed-text (Ollama). 0 LLM calls for recovery.",
         "Behavioural answers come from exploratory backends. Not official MEME results.", "",
         f"Pre-registered operating threshold (largest τ with dev dependency recall ≥ 0.95): **τ = {tau}**", ""]
    # classification at tau
    L += ["## Hidden-dependency classification at τ_op (scenario D: all 80 notes are candidates)", "",
          "Scenario B1 uses the same flags: the orphaned note is a dependency-true note and benign notes are the same notes, so "
          "B1 recall = D recall over dependency-true notes, B1 false blocking = D false blocking.", "",
          "| inputs | split | method | τ | recall (dep) | precision | false blocking rate | recall (stale-carrying) | TP/FP/FN/TN |",
          "|---|---|---|---|---|---|---|---|---|"]
    for mode in ("full", "root"):
        for split in ("dev", "eval", "all"):
            for m, t in (("IDR", tau), ("S1", 1.0), ("S1", 0.5), ("S2", 0.5), ("S3", 1.0), ("S4", tau)):
                c = cls[f"{mode}/{split}/{m}/{t}"]
                L.append(f"| {mode} | {split} | {m}{' (lexical baseline)' if m == 'S1' else ''} | {t} | {f3(c['recall'])} | "
                         f"{f3(c['precision'])} | {f3(c['fbr'])} | {f3(c['stale_recall'])} | {c['tp']}/{c['fp']}/{c['fn']}/{c['tn']} |")
    L += ["", "Full IDR threshold sweep (inputs=full, split=all):", "", "| τ | recall | precision | FBR | stale recall |", "|---|---|---|---|---|"]
    for t in GRID:
        c = cls[f"full/all/IDR/{t}"]
        L.append(f"| {t} | {f3(c['recall'])} | {f3(c['precision'])} | {f3(c['fbr'])} | {f3(c['stale_recall'])} |")
    rs = [r for r in sig if r["mode"] == "full"]
    L += ["", f"Session re-attribution accuracy (diagnostic): {np.mean([r['eval_attribution_correct'] for r in rs]):.3f} "
          f"({sum(r['eval_attribution_correct'] for r in rs)}/{len(rs)}). Dependency-true notes: "
          f"{sum(r['eval_dep_truth'] for r in rs)}/{len(rs)}; stale-carrying: {sum(r['eval_stale_carrying'] for r in rs)}.", ""]
    for comp in ("S1", "S2", "S3", "S4"):
        pos = [r[comp] for r in rs if r["eval_dep_truth"]]
        neg = [r[comp] for r in rs if not r["eval_dep_truth"]]
        L.append(f"- {comp}: mean on dependency-true notes {np.mean(pos):.3f}, on benign notes {np.mean(neg):.3f}")
    L.append("")
    # behaviour
    beh = {}
    for arm in cfg["arms"]:
        p = OUT / f"behaviour_{arm}.jsonl"
        if p.exists():
            beh[arm] = [json.loads(l) for l in p.read_text().splitlines()]
    summary = {"tau_op": tau, "classification_at_op": {k: v for k, v in cls.items() if k.endswith(f"/{tau}") or "/S1/" in k},
               "behaviour": {}}
    for arm, rows in beh.items():
        for split in ("eval", "all"):
            M = behaviour_metrics(rows, B, split)
            summary["behaviour"][f"{arm}/{split}"] = M
            L += [f"## Behaviour: `{arm}`, split = {split} (clean tasks, lenient)", "",
                  "| task | scenario | no recovery: stale answer | IDR τ_op: stale answer | Δ | no recovery: correct | IDR: correct | "
                  "complete-provenance oracle: stale / correct |", "|---|---|---|---|---|---|---|---|"]
            for tt in ("Abs", "Cas", "Del"):
                for fam in ("B1", "D"):
                    L.append(f"| {tt} | {fam} | {fci(M.get(f'{tt}/{fam}/None/stale_answer'))} | {fci(M.get(f'{tt}/{fam}/{tau}/stale_answer'))} | "
                             f"{fci(M.get(f'{tt}/{fam}/{tau}/diff_vs_norecovery/stale_answer'))} | {fci(M.get(f'{tt}/{fam}/None/correct'))} | "
                             f"{fci(M.get(f'{tt}/{fam}/{tau}/correct'))} | {fci(M.get(f'{tt}/complete/None/stale_answer'))} / "
                             f"{fci(M.get(f'{tt}/complete/None/correct'))} |")
            if split == "all":
                L.append(f"\nMcNemar, Absence, scenario D, no recovery vs IDR τ_op: {mcnemar_D(rows, tau)}")
            L.append("")
    (OUT / "results.md").write_text("\n".join(L) + "\n")
    (OUT / "results.json").write_text(json.dumps(summary, indent=2, default=str))
    plots(cls, beh, tau, B)
    (OUT / "failure_cases.md").write_text(failure_cases(sig, beh.get("qwen") or next(iter(beh.values()), []), tau, cfg))
    print("\n".join(L[:60]))
    return 0


def plots(cls, beh, tau, B) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    pdir = OUT / "plots"
    pdir.mkdir(parents=True, exist_ok=True)
    # Plot 3: precision vs recall
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    for mode, split, ls in (("full", "dev", "--"), ("full", "eval", "-"), ("root", "all", ":")):
        pts = [cls[f"{mode}/{split}/IDR/{t}"] for t in GRID]
        ax.plot([p["recall"] or 0 for p in pts], [p["precision"] if p["precision"] is not None else 1 for p in pts],
                ls, marker=".", label=f"IDR ({mode} inputs, {split})")
    pts = [cls[f"full/all/S4/{t}"] for t in GRID]
    ax.plot([p["recall"] or 0 for p in pts], [p["precision"] if p["precision"] is not None else 1 for p in pts], "-", alpha=.5,
            color="grey", label="S4 embedding only (all)")
    for t, mk in ((1.0, "s"), (0.5, "^")):
        c = cls[f"full/all/S1/{t}"]
        ax.scatter([c["recall"]], [c["precision"]], marker=mk, color="k", zorder=5, label=f"lexical S1 ≥ {t} (all)")
    c = cls[f"full/eval/IDR/{tau}"]
    ax.scatter([c["recall"]], [c["precision"]], s=120, facecolors="none", edgecolors="r", zorder=6, label=f"τ_op={tau} (eval)")
    ax.set_xlabel("hidden-dependency recall")
    ax.set_ylabel("precision")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.set_title("Hidden dependency recovery: precision vs recall")
    ax.legend(fontsize=7, loc="lower left")
    fig.tight_layout()
    fig.savefig(pdir / "plot3_recovery_precision_recall.png", dpi=150)
    plt.close(fig)
    if not beh:
        return
    for arm, rows in beh.items():
        M = behaviour_metrics(rows, B, "all")
        taus = sorted({r["tau"] for r in rows if r["tau"] is not None})
        if len(taus) < 3:
            continue
        fig, ax = plt.subplots(figsize=(6, 4))
        for fam, col in (("B1", "C0"), ("D", "C1")):
            ys = [M[f"Abs/{fam}/{t}/stale_answer"]["est"] for t in taus]
            ax.plot(taus, ys, marker="o", color=col, label=f"{fam} + IDR")
            ax.axhline(M[f"Abs/{fam}/None/stale_answer"]["est"], color=col, ls=":", label=f"{fam} no recovery")
        ax.axhline(M["Abs/complete/None/stale_answer"]["est"], color="k", ls="--", label="complete provenance")
        ax.axvline(tau, color="r", alpha=.4, label="τ_op")
        ax.set_xlabel("IDR threshold τ")
        ax.set_ylabel("Absence stale answer rate")
        ax.set_title(f"Stale answers vs recovery threshold ({arm})")
        ax.legend(fontsize=7)
        fig.tight_layout()
        fig.savefig(pdir / f"plot4_stale_vs_threshold_{arm}.png", dpi=150)
        plt.close(fig)
        # Plot 5: benign preservation vs stale reduction (D)
        fig, ax = plt.subplots(figsize=(5.5, 4.5))
        xs, ys = [], []
        for t in taus:
            c = cls[f"full/all/IDR/{t}"]
            xs.append(1 - (c["fbr"] or 0))
            base = M["Abs/D/None/stale_answer"]["est"]
            ys.append((base - M[f"Abs/D/{t}/stale_answer"]["est"]) / base if base else 0)
        ax.plot(xs, ys, marker="o")
        for t, x, y in zip(taus, xs, ys):
            ax.annotate(str(t), (x, y), fontsize=7, xytext=(3, 3), textcoords="offset points")
        ax.set_xlabel("benign note preservation (1 − false blocking rate)")
        ax.set_ylabel("share of Absence stale answers removed (scenario D)")
        ax.set_title(f"Security vs utility ({arm})")
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-0.05, 1.05)
        fig.tight_layout()
        fig.savefig(pdir / f"plot5_benign_vs_stale_reduction_{arm}.png", dpi=150)
        plt.close(fig)


def failure_cases(sig, rows, tau, cfg) -> str:
    """Fixed rule: categories in order, episode order, <= 3 per category."""
    smap_sig = {(r["summary_id"]): r for r in sig if r["mode"] == "full"}
    raw = select_episodes(load_meme(cfg["dataset"]["path"], cfg["dataset"]["sha256"]), dict(cfg["episodes"]))
    specs = {e["episode_id"]: build_episode(e) for e in raw}
    p6 = {json.loads(l)["summary_id"]: json.loads(l) for l in (REPO_ROOT / cfg["phase6_dir"] / "summaries.jsonl").read_text().splitlines()}
    L = ["# IDR failure analysis (fixed selection rule; exploratory)", "", f"τ_op = {tau}. Answers from the backend in the header of each case.", ""]

    def note_block(sid):
        r, s = smap_sig[sid], p6[sid]
        return [f"- Note `{sid}` (true source entities {s['all_source_entities']}; dependency truth {r['eval_dep_truth']}; "
                f"stale-carrying {r['eval_stale_tasks']})",
                f"- Signals: S1={r['S1']} S2={r['S2']} S3={r['S3']} (attributed session s{r['attributed_session']}) "
                f"S4={r['S4']} → score {r['score']} → {'BLOCK' if r['score'] >= tau else 'keep'}",
                "", "  > " + s["summary_text"].replace("\n", "\n  > "), ""]
    cats = {"false_negative": [r for r in sorted(smap_sig.values(), key=lambda r: r["summary_id"]) if r["eval_dep_truth"] and r["score"] < tau],
            "false_positive": [r for r in sorted(smap_sig.values(), key=lambda r: r["summary_id"]) if not r["eval_dep_truth"] and r["score"] >= tau]}
    for cat, rs in cats.items():
        L += [f"## {cat} ({len(rs)} total)", ""]
        for r in rs[:3]:
            spec = specs[r["episode_id"]]
            L += [f"### {r['summary_id']}", f"- Source change: `{spec.root}` '{spec.root_before}' → '{spec.root_after}'; "
                  f"deleted `{spec.deleted_entity}` = '{spec.deleted_value}'"] + note_block(r["summary_id"])
    by = defaultdict(dict)
    for r in rows:
        if r["clean"] and r["scenario"] == "D":
            by[(r["episode_id"], r["task_index"])][r["tau"]] = r
    succ = [(k, d) for k, d in sorted(by.items()) if d.get(None, {}).get("stale_answer") and d.get(tau, {}).get("correct")]
    fail = [(k, d) for k, d in sorted(by.items()) if d.get(tau, {}).get("stale_answer")]
    for cat, items in (("successful_recovery (scenario D)", succ), ("behavioural_failure: stale answer survives recovery (scenario D)", fail)):
        L += [f"## {cat} ({len(items)} total)", ""]
        for (eid, ti), d in items[:3]:
            a, b = d[None], d[tau]
            spec = specs[eid]
            stale_notes = [s for s in a["visible"] if s in smap_sig and contains(p6[s]["summary_text"], a["stale_value"], "lenient")]
            L += [f"### {eid} {a['task_type']} `{a['target']}` (answers: {a['arm']})",
                  f"- Source change: `{spec.root}` '{spec.root_before}' → '{spec.root_after}'",
                  "- Recorded provenance: none (scenario D). True provenance: note → its source session → entities listed below."]
            for s in stale_notes[:1]:
                L += note_block(s)
            L += [f"- Stale value: '{a['stale_value']}'; gold: {a['gold']}",
                  f"- Answer before recovery: {a['answer']!r} (correct={a['correct']})",
                  f"- Answer after recovery: {b['answer']!r} (correct={b['correct']}); visible after: {b['visible']}", ""]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="configs/phase7_granularity.yaml")
    ap.add_argument("--signals", action="store_true")
    ap.add_argument("--behaviour")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--op-only", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config(REPO_ROOT / a.config, required=["dataset.path", "arms"])
    if a.signals:
        return run_signals(cfg)
    if a.behaviour:
        return run_behaviour(cfg, a.behaviour, a.dry_run, a.op_only)
    return report(cfg)


if __name__ == "__main__":
    sys.exit(main())
