"""Provenance source scope: how much historical source context must an automatic provenance extractor see?
Design (pre-registered, committed before S1/S2 inference): docs/provenance_source_scope_design.md.

Reuses the learned-provenance-extraction prompt, parsing, operating points and frozen revocation evaluation unchanged
(src/experiments/learned_provenance_extraction.py, design commit 745a7d2). Only the candidate fact list changes.

Scopes (note written after session t): S0 = session t (the existing experiment); S1 = sessions t-1..t; S2 = sessions 0..t
(all history available at write time); S3 = whole episode incl. later sessions (DIAGNOSTIC ONLY, never deployable).
Retrieval (inside S2 only): per-claim top-k S2 facts by BM25 (bm25s, MEME's own BM25 settings) or nomic-embed-text
cosine; the note's candidate list = union of its claims' top-k, in original record order.

Usage:
  python -m src.experiments.provenance_source_scope --coverage               # S0-S3 coverage + perfect ceilings (no models)
  python -m src.experiments.provenance_source_scope --rank                   # embedding ranks (BM25 ranks via .venvs/meme, see --bm25-helper)
  python -m src.experiments.provenance_source_scope --retrieval-coverage     # R4/R8/R16/RALL coverage (no LLM)
  python -m src.experiments.provenance_source_scope --run qwen --scope S2    # LLM extraction (cached)
  python -m src.experiments.provenance_source_scope --report
"""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics as stt
import subprocess
import sys
import time
from collections import defaultdict
from typing import Any

import numpy as np

from src.experiments import learned_provenance_extraction as L
from src.experiments.summarization_laundering import invalid_entities
from src.utils.ollama_backend import OllamaEmbedder
from src.utils.run_metadata import REPO_ROOT, git_commit

OUT = REPO_ROOT / "results/provenance_source_scope"
PLOTS = REPO_ROOT / "plots/provenance_source_scope"
TOL = 0.008 + 0.02          # frozen security threshold (perfect coarse residual stale + pre-registered tolerance)
KS = (4, 8, 16)
NAMES = {"qwen": "Qwen", "llama": "Llama"}


# ============================================================ pools
def scope_pool(scope: str, spec, note) -> list:
    t = note.session_index
    if scope == "S0":
        return [r for r in spec.records if r.session_index == t]
    if scope == "S1":
        return [r for r in spec.records if r.session_index in (t - 1, t)]
    if scope == "S2":
        return [r for r in spec.records if r.session_index <= t]
    if scope == "S3":
        return list(spec.records)
    raise ValueError(scope)


def doc_text(r) -> str:
    return f"{r.entity}: {r.value}. {(r.original_text or r.text or '').strip()}"


def load_ranks() -> dict[str, dict[str, list[str]]]:
    """{selector: {claim_id: [record_id ranked best-first]}} restricted to the claim's S2 pool."""
    out = {}
    for sel in ("bm25", "embed"):
        p = OUT / f"ranks_{sel}.json"
        if p.exists():
            out[sel] = json.loads(p.read_text())
    return out


def retrieval_pool(sel: str, k: int, spec, note, claims, ranks) -> list:
    s2 = scope_pool("S2", spec, note)
    keep = set()
    for c in claims:
        keep |= set(ranks[sel][c["id"]][:k])
    return [r for r in s2 if r.record_id in keep]


def condition_pool(cond: str, spec, note, claims, ranks) -> list:
    if cond in ("S0", "S1", "S2", "S3"):
        return scope_pool(cond, spec, note)
    if cond.endswith("-RALL"):
        return scope_pool("S2", spec, note)
    sel, k = cond.split("-R")          # e.g. "bm25-R8"
    return retrieval_pool(sel, int(k), spec, note, claims, ranks)


# ============================================================ ranking (deterministic)
def rank_embed() -> None:
    raw, specs, sums, claims, by_note, notes = L.load_all()
    emb = OllamaEmbedder(OUT / "embedding_cache.jsonl", "nomic-embed-text")
    ranks = {}
    for n in notes:
        s2 = scope_pool("S2", specs[n.episode_id], n)
        D = np.array(emb.embed([doc_text(r) for r in s2]), dtype=float)
        D /= np.linalg.norm(D, axis=1, keepdims=True)
        for c in by_note[n.summary_id]:
            q = np.array(emb.embed([c["text"]])[0], dtype=float)
            q /= np.linalg.norm(q)
            sc = D @ q
            order = sorted(range(len(s2)), key=lambda i: (-sc[i], i))
            ranks[c["id"]] = [s2[i].record_id for i in order]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ranks_embed.json").write_text(json.dumps(ranks))


BM25_HELPER = r'''
import json, sys, bm25s
inp = json.load(open(sys.argv[1])); out = {}
for item in inp:
    docs = item["docs"]
    r = bm25s.BM25(method="lucene"); r.index(bm25s.tokenize(docs, show_progress=False), show_progress=False)
    for cid, q in item["queries"]:
        qt = bm25s.tokenize([q], show_progress=False)
        res, sc = r.retrieve(qt, k=len(docs), show_progress=False)
        idx = [int(i) for i in res[0]]; s = [float(x) for x in sc[0]]
        order = sorted(range(len(idx)), key=lambda j: (-s[j], idx[j]))
        out[cid] = [item["ids"][idx[j]] for j in order]
json.dump(out, open(sys.argv[2], "w"))
'''


def rank_bm25() -> None:
    raw, specs, sums, claims, by_note, notes = L.load_all()
    items = []
    for n in notes:
        s2 = scope_pool("S2", specs[n.episode_id], n)
        items.append({"ids": [r.record_id for r in s2], "docs": [doc_text(r) for r in s2],
                      "queries": [[c["id"], c["text"]] for c in by_note[n.summary_id]]})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "_bm25_in.json").write_text(json.dumps(items))
    (OUT / "_bm25_helper.py").write_text(BM25_HELPER)
    py = REPO_ROOT / ".venvs/meme/bin/python"          # bm25s 0.3.16, the MEME BM25 agent's environment
    subprocess.run([str(py), str(OUT / "_bm25_helper.py"), str(OUT / "_bm25_in.json"), str(OUT / "ranks_bm25.json")], check=True)


# ============================================================ coverage (no LLM)
def coverage_rows(conds: list[str]) -> list[dict[str, Any]]:
    raw, specs, sums, claims, by_note, notes = L.load_all()
    ranks = load_ranks()
    ref = {c["id"]: set(c["parents"]) for c in claims}
    rows = []
    for cond in conds:
        sizes, pairs, chars, pe = [], 0, [], {}
        for n in notes:
            cl = by_note[n.summary_id]
            p = condition_pool(cond, specs[n.episode_id], n, cl, ranks)
            sizes.append(len(p)); pairs += len(p) * len(cl)
            chars.append(len(L.build_prompt(n, cl, p)))
            for c in cl:
                pe[c["id"]] = {r.entity for r in p}
        reach = {k: v & pe[k] for k, v in ref.items()}
        nr = sum(len(v) for v in reach.values())
        ev = L.eval_graph(reach, raw, specs, sums)
        rows.append({"condition": cond, "facts_mean": stt.mean(sizes), "facts_median": stt.median(sizes), "facts_max": max(sizes),
                     "pairs": pairs, "prompt_chars_mean": stt.mean(chars), "reachable": nr, "coverage": nr / 298,
                     "ceiling_RSR": ev["RSR"], "ceiling_inv_visible": ev["inv_visible"], "ceiling_collateral": ev["collateral"],
                     "ceiling_val_hidden": ev["val_hidden"], "ceiling_BMP": ev["benign_preservation"],
                     "ceiling_vlps": ev["valid_lost_per_stale_removed"], "ceiling_pass": ev["RSR"] <= TOL,
                     "unreachable": sorted([f"{k}:{e}" for k, v in ref.items() for e in v - pe[k]])})
    return rows


def print_cov(rows):
    for r in rows:
        print(f"{r['condition']:<12} facts {r['facts_mean']:.1f}/{r['facts_median']}/{r['facts_max']}  pairs {r['pairs']}  chars {r['prompt_chars_mean']:.0f}  "
              f"reach {r['reachable']}/298={r['coverage']:.3f}  ceiling RSR {r['ceiling_inv_visible']}/121={r['ceiling_RSR']:.3f} "
              f"coll {r['ceiling_val_hidden']}/174={r['ceiling_collateral']:.3f} {'PASS' if r['ceiling_pass'] else 'FAIL'}")


# ============================================================ inference (cached, prompt template unchanged)
def _caches(arm):
    cache = {}
    for p in (L.OUT / f"cache_{arm}.jsonl", OUT / f"cache_{arm}.jsonl"):
        if p.exists():
            for l in p.read_text().splitlines():
                if l.strip():
                    r = json.loads(l)
                    cache[r["key"]] = r
    return cache


def prompt_key(model, prompt):
    return hashlib.sha256(json.dumps({"model": model, "options": L.OPTIONS, "format": "json", "prompt": prompt}, sort_keys=True).encode()).hexdigest()


def run(arm: str, cond: str) -> None:
    model = L.MODELS[arm]
    raw, specs, sums, claims, by_note, notes = L.load_all()
    ranks = load_ranks()
    cache = _caches(arm)
    OUT.mkdir(parents=True, exist_ok=True)
    t0, new, hits = time.time(), 0, 0
    for i, n in enumerate(notes):
        cl = by_note[n.summary_id]
        prompt = L.build_prompt(n, cl, condition_pool(cond, specs[n.episode_id], n, cl, ranks))
        key = prompt_key(model, prompt)
        if key in cache:
            hits += 1
            continue
        for attempt in range(3):
            try:
                st = time.time()
                d = L._post({"model": model, "prompt": prompt, "stream": False, "format": "json", "options": L.OPTIONS})
                entry = {"key": key, "arm": arm, "model": model, "note_id": n.summary_id, "options": L.OPTIONS, "format": "json",
                         "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "text": d.get("response", ""),
                         "prompt_tokens": d.get("prompt_eval_count"), "output_tokens": d.get("eval_count"), "sec": round(time.time() - st, 2)}
                with open(OUT / f"cache_{arm}.jsonl", "a") as f:
                    f.write(json.dumps(entry) + "\n")
                cache[key] = entry
                new += 1
                break
            except Exception as e:
                print(f"retry {n.summary_id}: {e}", file=sys.stderr)
                time.sleep(5)
        print(f"[{arm} {cond}] {i + 1}/{len(notes)} {n.summary_id} ({time.time() - t0:.0f}s)", flush=True)
    meta = {"arm": arm, "condition": cond, "model": model, "new_calls": new, "cache_hits": hits, "wall_sec": round(time.time() - t0, 1), "git_commit": git_commit(REPO_ROOT)}
    with open(OUT / "run_meta.jsonl", "a") as f:
        f.write(json.dumps(meta) + "\n")
    print(json.dumps(meta))


def parse_cond(arm, cond, notes, by_note, specs, ranks):
    """Same parsing rules as the S0 experiment, applied to the prompt actually sent for this condition."""
    model = L.MODELS[arm]
    cache = _caches(arm)
    links, diag, toks, secs = defaultdict(dict), defaultdict(int), [], []
    for n in notes:
        cl = by_note[n.summary_id]
        pool = condition_pool(cond, specs[n.episode_id], n, cl, ranks)
        r = cache.get(prompt_key(model, L.build_prompt(n, cl, pool)))
        if r is None:
            diag["missing_notes"] += 1
            continue
        if r.get("prompt_tokens"):
            toks.append(r["prompt_tokens"])
        if r.get("sec"):
            secs.append(r["sec"])
        valid = {x.record_id for x in pool}
        cids = {L.local_id(c["id"]): c["id"] for c in cl}
        try:
            obj = json.loads(r["text"])
        except Exception:
            diag["json_fail"] += 1
            continue
        if isinstance(obj, dict) and len(obj) == 1 and isinstance(next(iter(obj.values())), dict) and not any(k in cids for k in obj):
            obj = next(iter(obj.values()))
        if not isinstance(obj, dict):
            diag["json_not_object"] += 1
            continue
        for k, v in obj.items():
            if k not in cids:
                diag["unknown_claim_key"] += 1
                continue
            for it in (v if isinstance(v, list) else [v]):
                if not isinstance(it, dict):
                    diag["malformed_link"] += 1
                    continue
                rid, rel = str(it.get("source_record_id", "")).strip(), str(it.get("relation", "")).strip().upper()
                if rid not in valid:
                    diag["invalid_record_id"] += 1
                    continue
                if rel not in ("DIRECT", "POSSIBLE"):
                    diag["none_or_unknown_relation"] += 1
                    continue
                prev = links[cids[k]].get(rid)
                links[cids[k]][rid] = "DIRECT" if "DIRECT" in (prev, rel) else "POSSIBLE"
    cost = {"prompt_tokens_mean": stt.mean(toks) if toks else None, "sec_mean": stt.mean(secs) if secs else None}
    return links, dict(diag), cost


# ============================================================ report
def report(conds_llm: list[str]) -> None:
    raw, specs, sums, claims, by_note, notes = L.load_all()
    ranks = load_ranks()
    rec_entity = {r.record_id: r.entity for s in specs.values() for r in s.records}
    ref = {c["id"]: set(c["parents"]) for c in claims}
    inv_by_claim = {c["id"]: invalid_entities(specs[c["note_id"].split(":")[0]]) for c in claims}
    note_by = {n.summary_id: n for n in notes}
    rows, diags = [], {}
    for cond in conds_llm:
        pe = {}
        for n in notes:
            cl = by_note[n.summary_id]
            ents = {r.entity for r in condition_pool(cond, specs[n.episode_id], n, cl, ranks)}
            for c in cl:
                pe[c["id"]] = ents
        reach = {k: v & pe[k] for k, v in ref.items()}
        n_reach = sum(len(v) for v in reach.values())
        graphs = {}
        for arm in ("qwen", "llama"):
            links, d, cost = parse_cond(arm, cond, notes, by_note, specs, ranks)
            diags[f"{arm}:{cond}"] = {**d, **cost}
            if d.get("missing_notes", 0) == len(notes):
                continue
            graphs[f"{NAMES[arm]} strict"] = (L.to_entities(links, rec_entity, {"DIRECT"}), cost, d)
            graphs[f"{NAMES[arm]} recall-first"] = (L.to_entities(links, rec_entity, {"DIRECT", "POSSIBLE"}), cost, d)
        if "Qwen recall-first" in graphs and "Llama recall-first" in graphs:
            q, l = graphs["Qwen recall-first"][0], graphs["Llama recall-first"][0]
            graphs["Union-recall"] = ({c: q.get(c, set()) | l.get(c, set()) for c in set(q) | set(l)}, {}, {})
        for name, (g, cost, d) in graphs.items():
            P = {(c, e) for c, es in g.items() for e in es}
            T = {(c, e) for c, es in ref.items() for e in es}
            Tr = {(c, e) for c, es in reach.items() for e in es}
            tp = len(P & T)
            prec = tp / len(P) if P else None
            e2e = tp / 298
            f1 = 2 * prec * e2e / (prec + e2e) if prec and e2e else 0.0
            ev = L.eval_graph(g, raw, specs, sums)
            rows.append({"condition": cond, "extractor": name, "coverage": n_reach / 298, "reachable": n_reach, "predicted": len(P), "tp": tp,
                         "within_scope_recall": len(P & Tr) / len(Tr) if Tr else None, "end_to_end_recall": e2e, "precision": prec, "f1": f1,
                         "scope_miss": len(T - Tr), "extractor_fn": len(Tr - P), "extractor_fp": len(P - T), "meets_96": e2e >= 0.96,
                         **ev, "pass": ev["RSR"] <= TOL, "prompt_tokens_mean": cost.get("prompt_tokens_mean"), "sec_mean": cost.get("sec_mean")})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "extraction_results.json").write_text(json.dumps({"rows": rows, "parse_diagnostics": diags, "git_commit": git_commit(REPO_ROOT)}, indent=1, default=list))
    with open(OUT / "predictions.jsonl", "w") as f:
        for c in claims:
            rec = {"claim_id": c["id"], "text": c["text"], "reference": sorted(ref[c["id"]]), "invalid": sorted(ref[c["id"]] & inv_by_claim[c["id"]])}
            f.write(json.dumps(rec) + "\n")
    return rows, diags


def _f(x, d=3):
    return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def write_all(conds=("S0", "S1", "S2", "bm25-R8")) -> None:
    from src.experiments import revocation_blast_radius as R
    raw, specs, sums, claims, by_note, notes = L.load_all()
    cov = json.loads((OUT / "scope_coverage.json").read_text())
    rcov = json.loads((OUT / "retrieval_coverage.json").read_text())
    rows, diags = report(list(conds))
    ref = {c["id"]: set(c["parents"]) for c in claims}
    ideal = L.eval_graph(ref, raw, specs, sums)
    co = R.evaluate("note_session", raw, specs, sums, "strict")["summary"]
    coarse = {"RSR": co["RSR"]["est"], "collateral": co["global_collateral"], "inv_visible": co["counts"]["inv_visible"], "val_hidden": co["counts"]["val_hidden"]}
    lab = {"S0": "S0 current session", "S1": "S1 + previous session", "S2": "S2 all prior history", "S3": "S3 full episode (diagnostic)", "bm25-R8": "S2 → BM25 top-8 per claim"}
    M = ["# Provenance source scope: results", "",
         "Reference = controlled reference provenance mapping (298 claim→entity links). Revocation metrics = frozen Part 1 evaluation (121 stale / 174 valid "
         "fact mentions). Security threshold = frozen RSR ≤ 0.028. Exploratory local models; deterministic scoring; not official MEME results.", "",
         "## 1. Scope coverage and perfect-extractor ceilings (no models)", "",
         "| Scope | Facts/note mean / median / max | Claim–fact pairs | Prompt chars | Reachable | Coverage | Ceiling RSR | Ceiling collateral | Ceiling benign pres. | ≤ 0.028 |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in cov + [x for x in rcov if x["condition"] != "bm25-RALL"]:
        M.append(f"| {lab.get(r['condition'], r['condition'])} | {r['facts_mean']:.1f} / {r['facts_median']} / {r['facts_max']} | {r['pairs']:,} | {r['prompt_chars_mean']:.0f} | "
                 f"{r['reachable']} | {r['coverage']:.3f} | {r['ceiling_inv_visible']}/121 = {r['ceiling_RSR']:.3f} | {r['ceiling_val_hidden']}/174 = {r['ceiling_collateral']:.3f} | "
                 f"{r['ceiling_BMP']:.3f} | {'PASS' if r['ceiling_pass'] else 'FAIL'} |")
    M += ["", "## 2. Automatic extraction quality", "",
          "| Scope | Extractor | Coverage | Predicted | Within-scope recall | End-to-end recall | ≥ 0.96? | Precision | F1 | Scope miss (A) | Extractor FN (B) | Extractor FP (C) |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        M.append(f"| {lab[r['condition']]} | {r['extractor']} | {r['coverage']:.3f} | {r['predicted']} | {_f(r['within_scope_recall'])} | {_f(r['end_to_end_recall'])} | "
                 f"{'YES' if r['meets_96'] else 'NO'} | {_f(r['precision'])} | {_f(r['f1'])} | {r['scope_miss']} | {r['extractor_fn']} | {r['extractor_fp']} |")
    M += ["", "## 3. Downstream revocation", "",
          "| Scope | Provenance graph | RSR [95% CI] | Stale visible | Collateral | Valid hidden | Benign pres. | Valid lost / stale removed | ≤ 0.028 | Prompt tokens (mean) | Sec / note |",
          "|---|---|---|---|---|---|---|---|---|---|---|",
          f"| reference | Ideal fine (full reference mapping) | {ideal['RSR']:.3f} | {ideal['inv_visible']}/121 | {ideal['collateral']:.3f} | {ideal['val_hidden']}/174 | {ideal['benign_preservation']:.3f} | "
          f"{_f(ideal['valid_lost_per_stale_removed'], 2)} | {'PASS' if ideal['RSR'] <= TOL else 'FAIL'} | – | – |",
          f"| reference | Coarse whole-note (session) | {coarse['RSR']:.3f} | {coarse['inv_visible']}/121 | {coarse['collateral']:.3f} | {coarse['val_hidden']}/174 | {1 - coarse['collateral']:.3f} | 0.95 | PASS | – | – |"]
    for r in rows:
        ci = f" [{r['RSR_ci'][0]:.2f}, {r['RSR_ci'][1]:.2f}]" if r.get("RSR_ci") and r["RSR_ci"][0] is not None else ""
        M.append(f"| {lab[r['condition']]} | {r['extractor']} | {r['RSR']:.3f}{ci} | {r['inv_visible']}/121 | {r['collateral']:.3f} | {r['val_hidden']}/174 | {r['benign_preservation']:.3f} | "
                 f"{_f(r['valid_lost_per_stale_removed'], 2)} | {'PASS' if r['pass'] else 'FAIL'} | {_f(r['prompt_tokens_mean'], 0)} | {_f(r['sec_mean'], 1)} |")
    M += ["", "## 4. Parse diagnostics (parsing only)", "", "```", json.dumps(diags, indent=1, default=list), "```", ""]
    (OUT / "results.md").write_text("\n".join(M))
    # ---------------- plots
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    PLOTS.mkdir(parents=True, exist_ok=True)
    # Fig 1 frontier
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.4))
    pts = [(lab.get(r["condition"], r["condition"]).split(" ")[0] if r["condition"] in lab else r["condition"], r) for r in cov[:3] + rcov]
    for ax, key, xl in ((axs[0], "pairs", "Candidate claim–fact pairs (all 80 notes)"), (axs[1], "prompt_chars_mean", "Mean prompt size (characters)")):
        for name, r in pts:
            if r["condition"] in ("bm25-RALL", "bm25-R16", "embed-R16"):
                continue
            c = "#2A78D6" if r["condition"].startswith("S") else ("#EB6834" if r["condition"].startswith("bm25") else "#2E7D4F")
            ax.scatter(r[key], r["coverage"], color=c, s=55, zorder=3, marker="o" if r["condition"].startswith("S") else "s")
            ax.annotate(r["condition"].replace("embed", "emb").replace("S2", "S2 (= R16)"), (r[key], r["coverage"]), textcoords="offset points", xytext=(5, -10 if "embed" in r["condition"] else 4), fontsize=8)
        ax.axhline(0.96, color="#5B6573", ls="--", lw=1)
        ax.text(ax.get_xlim()[0], 0.962, " ≈96% recall requirement (noise model)", fontsize=7.5, color="#5B6573")
        ax.set_xlabel(xl); ax.set_ylabel("Reference-link coverage"); ax.set_ylim(0.86, 1.01); ax.grid(alpha=0.3)
    fig.suptitle("Where must provenance look? Source-scope coverage vs candidate cost (blue = scopes, orange = BM25, green = embedding)", fontsize=10.5)
    fig.tight_layout(); fig.savefig(PLOTS / "scope_cost_frontier.png", dpi=200); plt.close(fig)
    # Fig 2 security-utility
    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    def pt(x, y, label, c, m="o", off=(6, 4)):
        ax.scatter(x, y, color=c, marker=m, s=70, zorder=3); ax.annotate(label, (x, y), textcoords="offset points", xytext=off, fontsize=8)
    pt(ideal["collateral"], ideal["RSR"], "Ideal fine", "#2A78D6", "*")
    pt(coarse["collateral"], coarse["RSR"], "Coarse whole-note", "#EB6834", "*")
    for r in cov[:3]:
        pt(r["ceiling_collateral"], r["ceiling_RSR"], f"Perfect {r['condition']} ceiling", "#8C9BB0", "^", (6, -2))
    best_ret = None
    for r in rows:
        key = (r["condition"], r["extractor"])
        if key in (("S0", "Qwen recall-first"), ("S0", "Llama recall-first"), ("S2", "Qwen recall-first"), ("S2", "Llama recall-first"), ("S2", "Union-recall")):
            c = {"Qwen recall-first": "#2E7D4F", "Llama recall-first": "#6B4FA0", "Union-recall": "#A63D32"}[r["extractor"]]
            pt(r["collateral"], r["RSR"], f"{r['extractor'].split(' ')[0]} {r['condition']}" + (" RF" if "recall" in r["extractor"] and "Union" not in r["extractor"] else ""), c, "o" if r["condition"] == "S0" else "s")
        if r["condition"] == "bm25-R8" and (best_ret is None or (r["RSR"], r["collateral"]) < (best_ret["RSR"], best_ret["collateral"])):
            best_ret = r
    if best_ret:
        pt(best_ret["collateral"], best_ret["RSR"], f"BM25-R8 {best_ret['extractor']}", "#B26B00", "D", (-40, -14))
    ax.axhline(TOL, color="#5B6573", ls="--", lw=1); ax.text(0.40, TOL + 0.004, "frozen security threshold RSR = 0.028", fontsize=8, color="#5B6573")
    ax.set_xlabel("Collateral loss (valid facts hidden)"); ax.set_ylabel("Residual stale rate"); ax.set_xlim(-0.02, 0.72); ax.set_ylim(bottom=-0.005)
    ax.set_title("End-to-end security vs utility of automatic provenance (bottom-left is best)", fontsize=10.5); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(PLOTS / "security_vs_collateral.png", dpi=200); plt.close(fig)
    # Fig 3 decomposition
    sel = [r for r in rows if r["extractor"] in ("Qwen recall-first", "Llama recall-first", "Union-recall")]
    fig, ax = plt.subplots(figsize=(10, 4.4))
    labels = [f"{r['condition']}\n{r['extractor'].replace(' recall-first', ' RF')}" for r in sel]
    a = [r["scope_miss"] for r in sel]; b = [r["extractor_fn"] for r in sel]
    ax.bar(labels, a, color="#8C9BB0", label="A: unavailable (outside source scope)")
    ax.bar(labels, b, bottom=a, color="#A63D32", label="B: available but missed by extractor")
    for i, (x, y) in enumerate(zip(a, b)):
        ax.text(i, x + y + 1, str(x + y), ha="center", fontsize=8)
    ax.set_ylabel("Missed reference links (of 298)"); ax.legend(fontsize=8.5); ax.tick_params(axis="x", labelsize=7.5)
    ax.set_title("Why links are missed: source scope vs extractor", fontsize=10.5); ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(PLOTS / "miss_decomposition.png", dpi=200); plt.close(fig)
    print((OUT / "results.md").read_text())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--coverage", action="store_true")
    ap.add_argument("--rank", action="store_true")
    ap.add_argument("--retrieval-coverage", action="store_true")
    ap.add_argument("--run", choices=list(L.MODELS))
    ap.add_argument("--scope")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if a.coverage:
        rows = coverage_rows(["S0", "S1", "S2", "S3"])
        (OUT / "scope_coverage.json").write_text(json.dumps(rows, indent=1))
        print_cov(rows)
    if a.rank:
        rank_bm25()
        rank_embed()
    if a.retrieval_coverage:
        conds = [f"{s}-R{k}" for s in ("bm25", "embed") for k in KS] + ["bm25-RALL"]
        rows = coverage_rows(conds)
        (OUT / "retrieval_coverage.json").write_text(json.dumps(rows, indent=1))
        print_cov(rows)
    if a.run:
        run(a.run, a.scope)
    if a.report:
        write_all()
    return 0


if __name__ == "__main__":
    sys.exit(main())
