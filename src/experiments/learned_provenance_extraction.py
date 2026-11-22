"""Learned claim->fact provenance extraction (Qwen 2.5 7B, Llama 3.2 3B) plugged into the frozen blast-radius evaluation.
Design (pre-registered, committed before inference): docs/learned_provenance_extraction_design.md.

The models see only the note's claims (frozen Part 1 bullet segmentation) and the fact records of the note's own source
session. The controlled reference provenance mapping (frozen part1_claims.jsonl `parents`) is used ONLY for evaluation.

Usage:
  python -m src.experiments.learned_provenance_extraction --example          # print one complete prompt
  python -m src.experiments.learned_provenance_extraction --run qwen|llama   # inference (cached)
  python -m src.experiments.learned_provenance_extraction --report           # tables + plots
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any

from src.evaluation.deterministic_answers import contains
from src.experiments import revocation_blast_radius as R
from src.experiments.summarization_laundering import invalid_entities
from src.utils.run_metadata import REPO_ROOT, git_commit

OUT = REPO_ROOT / "results/learned_provenance_extraction"
PLOTS = REPO_ROOT / "plots/learned_provenance_extraction"
CLAIMS = REPO_ROOT / "results/revocation_blast_radius/part1_claims.jsonl"
MODELS = {"qwen": "qwen2.5:7b", "llama": "llama3.2:3b"}
OPTIONS = {"temperature": 0, "seed": 0, "num_ctx": 8192, "num_predict": 1024}
HOST = "http://localhost:11434"
MAX_SRC = 300

PROMPT_HEAD = """You are auditing the provenance of an AI assistant's long-term memory.

After one conversation session, the assistant wrote a memory note. The note has been split into numbered claims. You are also given every source fact recorded from that same conversation session.

TASK
For each claim, identify every source fact needed to support or justify that claim. A claim may depend on zero, one, or several source facts.

Label each relevant (claim, source fact) pair with one relation:
- DIRECT: the source fact clearly supports, states, or is necessary for the claim.
- POSSIBLE: the source fact plausibly contributes to the claim or its dependency, but the relationship is uncertain.
Do not list pairs with no meaningful provenance relationship.

Missing a true supporting fact is costly, so include uncertain links as POSSIBLE. Do not link facts that are unrelated to the claim.
"""

PROMPT_TAIL = """Return ONLY a JSON object. Use every claim ID as a key. The value is a list of links; use an empty list if the claim has no supporting source fact. Use the exact source_record_id strings shown above.
Example format:
{"c0": [{"source_record_id": "<record id>", "relation": "DIRECT"}, {"source_record_id": "<record id>", "relation": "POSSIBLE"}], "c1": []}
"""


# ============================================================ inputs
def load_all():
    raw, specs, sums = R.load_inputs()
    claims = [json.loads(l) for l in CLAIMS.read_text().splitlines() if l.strip()]
    by_note: dict[str, list[dict]] = defaultdict(list)
    for c in claims:
        by_note[c["note_id"]].append(c)
    notes = sorted([s for ss in sums.values() for s in ss], key=lambda s: (s.episode_id, s.session_index))
    return raw, specs, sums, claims, by_note, notes


def pool_for(spec, note) -> list:
    """Candidate pool: fact records of the note's own source session only (sessions 0-3; never the change session)."""
    return [r for r in spec.records if r.session_index == note.session_index]


def local_id(claim_id: str) -> str:
    return claim_id.split("#", 1)[1]


def build_prompt(note, claims, pool) -> str:
    lines = [PROMPT_HEAD, "CLAIMS"]
    for c in claims:
        lines.append(f'{local_id(c["id"])}: "{c["text"]}"')
    lines += ["", "SOURCE FACTS"]
    for r in pool:
        src = (r.original_text or r.text or "").strip().replace("\n", " ")
        if len(src) > MAX_SRC:
            src = src[:MAX_SRC] + "…"
        lines += [r.record_id, f"  entity: {r.entity}", f"  value: {r.value}", f'  source: "{src}"']
    lines += ["", PROMPT_TAIL]
    return "\n".join(lines)


# ============================================================ inference (cached)
def _post(payload: dict[str, Any], timeout: int = 600) -> dict[str, Any]:
    req = urllib.request.Request(f"{HOST}/api/generate", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def digest(model: str) -> str | None:
    req = urllib.request.Request(f"{HOST}/api/show", data=json.dumps({"model": model}).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read())
        return hashlib.sha256(json.dumps(d.get("details", {}), sort_keys=True).encode()).hexdigest()[:16] + ":" + str(d.get("modified_at"))
    except Exception:
        return None


def run(arm: str) -> None:
    model = MODELS[arm]
    raw, specs, sums, claims, by_note, notes = load_all()
    OUT.mkdir(parents=True, exist_ok=True)
    cache_p = OUT / f"cache_{arm}.jsonl"
    cache = {}
    if cache_p.exists():
        for l in cache_p.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                cache[r["key"]] = r
    t0, new, hits = time.time(), 0, 0
    for i, n in enumerate(notes):
        prompt = build_prompt(n, by_note[n.summary_id], pool_for(specs[n.episode_id], n))
        key = hashlib.sha256(json.dumps({"model": model, "options": OPTIONS, "format": "json", "prompt": prompt}, sort_keys=True).encode()).hexdigest()
        if key in cache:
            hits += 1
            continue
        for attempt in range(3):
            try:
                st = time.time()
                d = _post({"model": model, "prompt": prompt, "stream": False, "format": "json", "options": OPTIONS})
                entry = {"key": key, "arm": arm, "model": model, "note_id": n.summary_id, "options": OPTIONS, "format": "json",
                         "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "text": d.get("response", ""),
                         "prompt_tokens": d.get("prompt_eval_count"), "output_tokens": d.get("eval_count"), "sec": round(time.time() - st, 2)}
                with open(cache_p, "a") as f:
                    f.write(json.dumps(entry) + "\n")
                new += 1
                break
            except Exception as e:  # transient server error: retry same prompt
                print(f"retry {n.summary_id}: {e}", file=sys.stderr)
                time.sleep(5)
        print(f"[{arm}] {i + 1}/{len(notes)} {n.summary_id} ({time.time() - t0:.0f}s)", flush=True)
    meta = {"arm": arm, "model": model, "digest": digest(model), "options": OPTIONS, "format": "json", "new_calls": new, "cache_hits": hits,
            "wall_sec": round(time.time() - t0, 1), "git_commit": git_commit(REPO_ROOT)}
    (OUT / f"run_meta_{arm}.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))


# ============================================================ parsing
def parse(arm: str, notes, by_note, specs) -> tuple[dict[str, dict[str, str]], dict[str, Any]]:
    """Returns {claim_id: {record_id: relation}} and parse diagnostics. Parsing only; no repair of content."""
    cache = {}
    for l in (OUT / f"cache_{arm}.jsonl").read_text().splitlines():
        if l.strip():
            r = json.loads(l)
            cache[r["note_id"]] = r          # one prompt per note; last write wins (identical prompt)
    links: dict[str, dict[str, str]] = defaultdict(dict)
    diag = defaultdict(int)
    diag["bad_notes"] = []
    for n in notes:
        valid_ids = {r.record_id for r in pool_for(specs[n.episode_id], n)}
        cids = {local_id(c["id"]): c["id"] for c in by_note[n.summary_id]}
        r = cache.get(n.summary_id)
        if r is None:
            diag["missing_notes"] += 1
            continue
        try:
            obj = json.loads(r["text"])
        except Exception:
            diag["json_fail"] += 1
            diag["bad_notes"].append(n.summary_id)
            continue
        if isinstance(obj, dict) and len(obj) == 1 and isinstance(next(iter(obj.values())), dict) and not any(k in cids for k in obj):
            obj = next(iter(obj.values()))   # wrapper object, e.g. {"claims": {...}}
        if not isinstance(obj, dict):
            diag["json_not_object"] += 1
            diag["bad_notes"].append(n.summary_id)
            continue
        for k in cids:
            if k not in obj:
                diag["claim_key_missing"] += 1
        for k, v in obj.items():
            if k not in cids:
                diag["unknown_claim_key"] += 1
                continue
            items = v if isinstance(v, list) else [v]
            for it in items:
                if not isinstance(it, dict):
                    diag["malformed_link"] += 1
                    continue
                rid = str(it.get("source_record_id", "")).strip()
                rel = str(it.get("relation", "")).strip().upper()
                if rid not in valid_ids:
                    diag["invalid_record_id"] += 1
                    continue
                if rel not in ("DIRECT", "POSSIBLE"):
                    diag["none_or_unknown_relation"] += 1
                    continue
                prev = links[cids[k]].get(rid)
                links[cids[k]][rid] = "DIRECT" if "DIRECT" in (prev, rel) else "POSSIBLE"
                diag["links_" + rel] += 1
    return links, dict(diag)


def to_entities(links, rec_entity, rels) -> dict[str, set[str]]:
    return {cid: {rec_entity[rid] for rid, rel in d.items() if rel in rels} for cid, d in links.items()}


# ============================================================ evaluation
def eval_graph(pred: dict[str, set[str]], raw, specs, sums) -> dict[str, Any]:
    """Plug a predicted claim->entity provenance graph into the frozen Part 1 evaluation (algorithm unchanged:
    a claim unit is hidden iff its recorded parents intersect the invalidated entities)."""
    orig = R.build_episode_units

    def patched(rep, ep_id, notes, vals, inv, mode):
        units = R.build_units("claim_bullets", ep_id, notes, vals, inv, mode)
        for u in units:
            p = sorted(pred.get(u["id"], set()))
            u["parents"], u["revoked"] = p, bool(set(p) & inv)
        return units

    R.build_episode_units = patched
    try:
        res = R.evaluate("claim_bullets", raw, specs, sums, "strict")["summary"]
    finally:
        R.build_episode_units = orig
    c = res["counts"]
    return {"RSR": res["RSR"]["est"], "RSR_ci": res["RSR"]["ci95"], "collateral": res["global_collateral"],
            "benign_preservation": res["BMP"]["est"], "BMP_ci": res["BMP"]["ci95"],
            "valid_lost_per_stale_removed": res["collateral_per_revoked_stale"], "inv_visible": c.get("inv_visible", 0), "inv": c.get("inv", 0),
            "val_hidden": c.get("val_hidden", 0), "val": c.get("val", 0), "links": res["links"]}


def link_metrics(pred: dict[str, set[str]], ref: dict[str, set[str]], inv_by_claim: dict[str, set[str]]) -> dict[str, Any]:
    P = {(c, e) for c, es in pred.items() for e in es}
    T = {(c, e) for c, es in ref.items() for e in es}
    Tinv = {(c, e) for (c, e) in T if e in inv_by_claim[c]}
    tp = len(P & T)
    rec = tp / len(T) if T else None
    prec = tp / len(P) if P else None
    f1 = 2 * rec * prec / (rec + prec) if rec and prec else 0.0
    return {"predicted": len(P), "tp": tp, "fn": len(T - P), "fp": len(P - T), "recall": rec, "precision": prec, "f1": f1,
            "stale_link_recall": len(P & Tinv) / len(Tinv) if Tinv else None, "stale_links": len(Tinv), "meets_96": bool(rec is not None and rec >= 0.96)}


def report() -> None:
    raw, specs, sums, claims, by_note, notes = load_all()
    rec_entity = {r.record_id: r.entity for s in specs.values() for r in s.records}
    ref = {c["id"]: set(c["parents"]) for c in claims}
    inv_by_claim = {c["id"]: invalid_entities(specs[c["note_id"].split(":")[0]]) for c in claims}
    note_by_id = {n.summary_id: n for n in notes}
    pool_ents = {c["id"]: {r.entity for r in pool_for(specs[c["note_id"].split(":")[0]], note_by_id[c["note_id"]])} for c in claims}

    graphs, diags = {}, {}
    graphs["Ideal fine (reference)"] = ref
    graphs["Pool-restricted reference (ceiling)"] = {cid: es & pool_ents[cid] for cid, es in ref.items()}
    # deterministic lexical baseline over the same pool (value string match, same filter/matcher as the reference)
    lex = {}
    for c in claims:
        n = note_by_id[c["note_id"]]
        pool = pool_for(specs[n.episode_id], n)
        lex[c["id"]] = {r.entity for r in pool if r.value and len(r.value.strip()) >= 4 and r.value.strip().lower() not in ("none", "deleted")
                        and contains(c["text"], r.value, "strict")}
    graphs["Lexical pool baseline"] = lex
    parsed = {}
    for arm in ("qwen", "llama"):
        if not (OUT / f"cache_{arm}.jsonl").exists():
            continue
        links, d = parse(arm, notes, by_note, specs)
        parsed[arm], diags[arm] = links, d
        name = {"qwen": "Qwen", "llama": "Llama"}[arm]
        graphs[f"{name} strict"] = to_entities(links, rec_entity, {"DIRECT"})
        graphs[f"{name} recall-first"] = to_entities(links, rec_entity, {"DIRECT", "POSSIBLE"})
    if "qwen" in parsed and "llama" in parsed:
        q, l = graphs["Qwen recall-first"], graphs["Llama recall-first"]
        graphs["Union-recall"] = {cid: q.get(cid, set()) | l.get(cid, set()) for cid in set(q) | set(l)}

    rows = []
    for name, g in graphs.items():
        lm = link_metrics(g, ref, inv_by_claim)
        ev = eval_graph(g, raw, specs, sums)
        rows.append({"extractor": name, **lm, **ev})
    coarse = R.evaluate("note_session", raw, specs, sums, "strict")["summary"]
    cc = coarse["counts"]
    rows.append({"extractor": "Coarse whole-note (session)", "RSR": coarse["RSR"]["est"], "collateral": coarse["global_collateral"],
                 "benign_preservation": coarse["BMP"]["est"], "valid_lost_per_stale_removed": coarse["collateral_per_revoked_stale"],
                 "inv_visible": cc.get("inv_visible", 0), "inv": cc.get("inv", 0), "val_hidden": cc.get("val_hidden", 0), "val": cc.get("val", 0), "links": coarse["links"]})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps({"rows": rows, "parse_diagnostics": diags, "git_commit": git_commit(REPO_ROOT)}, indent=1, default=list))
    # per-claim predictions for audit
    with open(OUT / "predictions.jsonl", "w") as f:
        for c in claims:
            f.write(json.dumps({"claim_id": c["id"], "text": c["text"], "reference": sorted(ref[c["id"]]), "invalid": sorted(ref[c["id"]] & inv_by_claim[c["id"]]),
                                "pool_entities": sorted(pool_ents[c["id"]]),
                                **{f"{a}_links": parsed[a].get(c["id"], {}) for a in parsed}}) + "\n")
    write_md(rows, diags)
    plots(rows)
    print((OUT / "results.md").read_text())


def f(x, d=3):
    return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def write_md(rows, diags):
    L = ["# Learned claim→fact provenance extraction: results", "",
         "Agreement with the **controlled reference provenance mapping** (frozen Part 1 `parents`, built by controlled value matching), "
         "evaluated at the (claim, entity) level; predicted source records are mapped to their entity. Revocation metrics use the frozen "
         "Part 1 evaluation unchanged (strict matcher; 121 stale / 174 valid fact mentions). Exploratory local open models; not official MEME results.", "",
         "## 1. Extraction quality (298 reference links; 266 reachable inside the same-session candidate pool)", "",
         "| Extractor | Predicted links | TP | FN | FP | Recall | Precision | F1 | Stale-link recall | Recall ≥ 0.96? |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if "recall" not in r:
            continue
        L.append(f"| {r['extractor']} | {r['predicted']} | {r['tp']} | {r['fn']} | {r['fp']} | {f(r['recall'])} | {f(r['precision'])} | {f(r['f1'])} | "
                 f"{f(r['stale_link_recall'])} ({r['stale_links']}) | {'YES' if r['meets_96'] else 'NO'} |")
    L += ["", "## 2. Revocation outcome (frozen evaluation, predicted graph plugged in)", "",
          "| Provenance graph | Residual stale rate [95% CI] | Stale visible | Collateral loss | Valid hidden | Benign preservation [95% CI] | Valid lost per stale removed | Links |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ci = lambda k: f" [{f(r[k][0], 2)}, {f(r[k][1], 2)}]" if r.get(k) and r[k][0] is not None else ""
        L.append(f"| {r['extractor']} | {f(r['RSR'])}{ci('RSR_ci')} | {r['inv_visible']}/{r['inv']} | {f(r['collateral'])} | {r['val_hidden']}/{r['val']} | "
                 f"{f(r['benign_preservation'])}{ci('BMP_ci')} | {f(r['valid_lost_per_stale_removed'], 2)} | {r['links']} |")
    L += ["", "## 3. Parse diagnostics (parsing only; no content repair)", "", "```", json.dumps(diags, indent=1, default=list), "```", ""]
    (OUT / "results.md").write_text("\n".join(L))


def plots(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    PLOTS.mkdir(parents=True, exist_ok=True)
    col = {"Ideal fine (reference)": "#2A78D6", "Coarse whole-note (session)": "#EB6834", "Pool-restricted reference (ceiling)": "#7FA8D9",
           "Lexical pool baseline": "#8C9BB0", "Qwen strict": "#2E7D4F", "Qwen recall-first": "#2E7D4F", "Llama strict": "#6B4FA0",
           "Llama recall-first": "#6B4FA0", "Union-recall": "#A63D32"}
    mk = {"strict": "o", "recall-first": "s", "Union-recall": "D"}
    # 1. operating points (precision vs recall)
    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    for r in rows:
        if "recall" not in r or r["extractor"].startswith("Ideal"):
            continue
        m = "D" if r["extractor"] == "Union-recall" else ("s" if "recall-first" in r["extractor"] else ("^" if "baseline" in r["extractor"] or "ceiling" in r["extractor"] else "o"))
        ax.scatter(r["recall"], r["precision"], s=70, marker=m, color=col.get(r["extractor"], "k"), zorder=3)
        ax.annotate(r["extractor"], (r["recall"], r["precision"]), textcoords="offset points", xytext=(6, 4), fontsize=8)
    ax.axvline(0.96, color="#5B6573", ls="--", lw=1)
    ax.text(0.962, 0.05, "≈96% recall\n(noise-model\nrequirement)", fontsize=7.5, color="#5B6573")
    ax.set_xlim(0, 1.05); ax.set_ylim(0, 1.05)
    ax.set_xlabel("Link recall vs reference mapping"); ax.set_ylabel("Link precision")
    ax.set_title("Provenance extraction operating points", fontsize=11)
    ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(PLOTS / "operating_points.png", dpi=200); plt.close(fig)
    # 2. security vs collateral
    fig, ax = plt.subplots(figsize=(6.8, 4.8))
    for r in rows:
        if r["extractor"] in ("Pool-restricted reference (ceiling)",):
            mark = "^"
        elif r["extractor"] == "Lexical pool baseline":
            mark = "^"
        else:
            mark = "D" if r["extractor"] == "Union-recall" else ("s" if "recall-first" in r["extractor"] else "o")
        ax.scatter(r["collateral"], r["RSR"], s=80, marker=mark, color=col.get(r["extractor"], "k"), zorder=3)
        ax.annotate(r["extractor"], (r["collateral"], r["RSR"]), textcoords="offset points", xytext=(6, 4), fontsize=8)
    ax.axhline(0.008 + 0.02, color="#5B6573", ls="--", lw=1)
    ax.text(0.45, 0.031, "pre-registered tolerance (0.028)", fontsize=7.5, color="#5B6573")
    ax.set_xlabel("Collateral loss (valid facts hidden)"); ax.set_ylabel("Residual stale rate (stale facts still visible)")
    ax.set_xlim(-0.02, 0.75); ax.set_ylim(bottom=-0.01)
    ax.set_title("Security vs collateral with LLM-extracted provenance", fontsize=11)
    ax.grid(alpha=0.3); fig.tight_layout(); fig.savefig(PLOTS / "security_vs_collateral.png", dpi=200); plt.close(fig)


def example(note_id: str = "pl_006:s3") -> str:
    raw, specs, sums, claims, by_note, notes = load_all()
    n = next(x for x in notes if x.summary_id == note_id)
    p = build_prompt(n, by_note[n.summary_id], pool_for(specs[n.episode_id], n))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "prompt_example_pl_006_s3.txt").write_text(p)
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--example", action="store_true")
    ap.add_argument("--run", choices=list(MODELS))
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    if a.example:
        print(example())
    if a.run:
        run(a.run)
    if a.report:
        report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
