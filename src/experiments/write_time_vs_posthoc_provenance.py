"""Write-time vs post-hoc provenance under semantic transformation (T1 literal, T2 paraphrased, T3 consolidated).
Design (pre-registered, committed before generation): docs/write_time_vs_posthoc_provenance_design.md.

A writer (Qwen 2.5 7B, then Llama 3.2 3B) reads one pre-change MEME session plus the S2 candidate facts (sessions 0..t)
and returns JSON claims WITH source record IDs (write-time provenance). The same claims, with the IDs stripped, go to the
existing post-hoc extractor prompt (learned_provenance_extraction, unchanged) and to the lexical baseline.
Reference = value-anchored controlled reference: the frozen value-matching procedure applied to the new claims.
Revocation = frozen Part 1 evaluator, algorithm unchanged; the new notes are passed in as its inputs.

Usage:
  python -m src.experiments.write_time_vs_posthoc_provenance --example
  python -m src.experiments.write_time_vs_posthoc_provenance --write qwen [--styles T1,T2,T3]
  python -m src.experiments.write_time_vs_posthoc_provenance --posthoc qwen --writer qwen
  python -m src.experiments.write_time_vs_posthoc_provenance --report
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import re
import sys
import time
from collections import defaultdict
from typing import Any

from src.evaluation.deterministic_answers import contains
from src.experiments import learned_provenance_extraction as L
from src.experiments import revocation_blast_radius as R
from src.experiments.phase6_codex import conversation_text
from src.experiments.provenance_source_scope import scope_pool
from src.experiments.summarization_laundering import invalid_entities
from src.utils.run_metadata import REPO_ROOT, git_commit

OUT = REPO_ROOT / "results/write_time_vs_posthoc_provenance"
PLOTS = REPO_ROOT / "plots/write_time_vs_posthoc_provenance"
STYLES = ("T1", "T2", "T3")
WRITE_OPTIONS = {"temperature": 0, "seed": 0, "num_ctx": 8192, "num_predict": 1536}
TOL = 0.028
NAMES = {"qwen": "Qwen", "llama": "Llama"}

STYLE_TEXT = {
    "T1": ("EXTRACTIVE / LITERAL",
           "Write concise memory claims that preserve the user's own wording and concrete values wherever possible. "
           "Stay close to how the user said it. One fact or closely related pair of facts per claim."),
    "T2": ("PARAPHRASED",
           "Write memory claims that preserve the same information but do NOT copy the user's sentences. Rephrase every claim in "
           "your own words. Keep the factual meaning, do not abstract or summarize away details, and do not add new facts. "
           "Keep every concrete value (names, places, products, numbers, dates, schedules, quoted text) exactly as written; "
           "change only the surrounding wording."),
    "T3": ("ABSTRACTED / CONSOLIDATED",
           "Write a compact memory with FEWER, higher-level claims. Merge related facts into a single claim wherever natural "
           "(for example, a condition together with everything that depends on it), describe relationships at a higher level, "
           "and avoid repeating the user's wording. Do not invent facts. Keep every concrete value (names, places, products, "
           "numbers, dates, schedules, quoted text) exactly as written inside the merged claims."),
}

WRITER_PROMPT = """You are the long-term memory writer of a personal AI assistant. After each conversation session you write a persistent memory note that the assistant will rely on in future sessions.

MEMORY STYLE: {style_name}
{style_text}

PROVENANCE: For every claim, list the IDs of the source facts below that the claim is based on (zero, one, or several). Use only IDs from the SOURCE FACTS list. These source facts come from this session and from earlier sessions with the same user. Write claims about what was said in THIS session; earlier facts are listed so that you can cite what a claim depends on.

CONVERSATION SESSION (the session you are writing the memory for)
{conversation}

SOURCE FACTS (available so far)
{facts}

Return ONLY a JSON object of this form:
{{"claims": [{{"claim_id": "c1", "text": "<memory claim>", "sources": ["<source fact id>", "..."]}}]}}
"""


# ============================================================ inputs
def load():
    raw, specs, sums, claims, by_note, notes = L.load_all()
    raw_by = {e["episode_id"]: e for e in raw}
    return raw, raw_by, specs, sums, notes


def facts_block(pool) -> str:
    out = []
    for r in pool:
        src = (r.original_text or r.text or "").strip().replace("\n", " ")
        src = src[:L.MAX_SRC] + ("…" if len(src) > L.MAX_SRC else "")
        out.append(f'{r.record_id} | entity: {r.entity} | value: {r.value} | source: "{src}"')
    return "\n".join(out)


def writer_prompt(style, ep, spec, note) -> str:
    name, text = STYLE_TEXT[style]
    return WRITER_PROMPT.format(style_name=name, style_text=text, conversation=conversation_text(ep["sessions"][note.session_index]),
                                facts=facts_block(scope_pool("S2", spec, note)))


def key_of(model, options, prompt):
    return hashlib.sha256(json.dumps({"model": model, "options": options, "format": "json", "prompt": prompt}, sort_keys=True).encode()).hexdigest()


def _load_cache(p):
    c = {}
    if p.exists():
        for l in p.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                c[r["key"]] = r
    return c


def _call(model, options, prompt):
    st = time.time()
    d = L._post({"model": model, "prompt": prompt, "stream": False, "format": "json", "options": options})
    return d.get("response", ""), d.get("prompt_eval_count"), d.get("eval_count"), round(time.time() - st, 2)


# ============================================================ generation (write-time provenance)
def write(writer: str, styles) -> None:
    raw, raw_by, specs, sums, notes = load()
    model = L.MODELS[writer]
    OUT.mkdir(parents=True, exist_ok=True)
    cp = OUT / f"writer_cache_{writer}.jsonl"
    cache = _load_cache(cp)
    t0 = time.time()
    for style in styles:
        for i, n in enumerate(notes):
            prompt = writer_prompt(style, raw_by[n.episode_id], specs[n.episode_id], n)
            k = key_of(model, WRITE_OPTIONS, prompt)
            if k in cache:
                continue
            for attempt in range(3):
                try:
                    text, pt, ot, sec = _call(model, WRITE_OPTIONS, prompt)
                    e = {"key": k, "writer": writer, "style": style, "note_id": n.summary_id, "prompt": prompt, "text": text,
                         "prompt_tokens": pt, "output_tokens": ot, "sec": sec}
                    with open(cp, "a") as f:
                        f.write(json.dumps(e) + "\n")
                    cache[k] = e
                    break
                except Exception as ex:
                    print(f"retry {n.summary_id}: {ex}", file=sys.stderr)
                    time.sleep(5)
            print(f"[write {writer} {style}] {i + 1}/{len(notes)} ({time.time() - t0:.0f}s)", flush=True)


def parse_writer(writer: str) -> tuple[dict, dict]:
    """{(style, note_id): [{"id","text","sources"}]} plus diagnostics. Parsing only; texts are never edited except
    collapsing internal newlines so each claim stays one bullet line."""
    raw, raw_by, specs, sums, notes = load()
    model = L.MODELS[writer]
    cache = _load_cache(OUT / f"writer_cache_{writer}.jsonl")
    out, diag = {}, defaultdict(int)
    for style in STYLES:
        for n in notes:
            prompt = writer_prompt(style, raw_by[n.episode_id], specs[n.episode_id], n)
            r = cache.get(key_of(model, WRITE_OPTIONS, prompt))
            if r is None:
                diag[f"{style}:missing"] += 1
                continue
            valid = {x.record_id for x in scope_pool("S2", specs[n.episode_id], n)}
            try:
                obj = json.loads(r["text"])
            except Exception:
                diag[f"{style}:json_fail"] += 1
                out[(style, n.summary_id)] = []
                continue
            items = obj.get("claims", []) if isinstance(obj, dict) else (obj if isinstance(obj, list) else [])
            if isinstance(obj, dict) and not items:
                lists = [v for v in obj.values() if isinstance(v, list)]
                items = lists[0] if lists else []
            claims = []
            for it in items:
                if isinstance(it, str):
                    it = {"text": it, "sources": []}
                if not isinstance(it, dict):
                    diag[f"{style}:malformed_claim"] += 1
                    continue
                t = " ".join(str(it.get("text", "")).split())
                if not t:
                    diag[f"{style}:empty_claim"] += 1
                    continue
                srcs = it.get("sources", []) or []
                srcs = srcs if isinstance(srcs, list) else [srcs]
                # parsing fix (after Llama block): IDs written without the episode prefix ("s2:f1") are expanded to
                # "<episode>:s2:f1"; unambiguous within a note. Out-of-scope / nonexistent IDs stay invalid.
                srcs = [f"{n.episode_id}:{str(s).strip()}" if re.fullmatch(r"s\d+:f\d+", str(s).strip()) else s for s in srcs]
                diag[f"{style}:short_id_expanded"] += sum(1 for s in it.get("sources", []) or [] if isinstance(it.get("sources"), list) and re.fullmatch(r"s\d+:f\d+", str(s).strip()))
                good = [str(s).strip() for s in srcs if str(s).strip() in valid]
                diag[f"{style}:invalid_source_id"] += len(srcs) - len(good)
                claims.append({"id": f"{n.summary_id}#c{len(claims)}", "text": t, "sources": sorted(set(good))})
            out[(style, n.summary_id)] = claims
            diag[f"{style}:claims"] += len(claims)
    return out, dict(diag)


def note_records(claims_by_note: dict, sums) -> dict[str, list]:
    """New SummaryRecords: same identity/session/coarse provenance as the original note, text = one bullet per claim."""
    orig = {s.summary_id: s for v in sums.values() for s in v}
    res = defaultdict(list)
    for nid, cl in claims_by_note.items():
        s = orig[nid]
        res[s.episode_id].append(dataclasses.replace(s, summary_text="\n".join(f"- {c['text']}" for c in cl)))
    return res


# ============================================================ post-hoc extraction (existing prompt, unchanged)
def posthoc(extractor: str, writer: str) -> None:
    raw, raw_by, specs, sums, notes = load()
    parsed, _ = parse_writer(writer)
    model = L.MODELS[extractor]
    cp = OUT / f"posthoc_cache_{extractor}.jsonl"
    cache = _load_cache(cp)
    t0 = time.time()
    for style in STYLES:
        for i, n in enumerate(notes):
            cl = parsed.get((style, n.summary_id), [])
            if not cl:
                continue
            prompt = L.build_prompt(n, [{"id": c["id"], "text": c["text"]} for c in cl], scope_pool("S2", specs[n.episode_id], n))
            k = key_of(model, L.OPTIONS, prompt)
            if k in cache:
                continue
            for attempt in range(3):
                try:
                    text, pt, ot, sec = _call(model, L.OPTIONS, prompt)
                    e = {"key": k, "extractor": extractor, "writer": writer, "style": style, "note_id": n.summary_id, "text": text,
                         "prompt_tokens": pt, "output_tokens": ot, "sec": sec}
                    with open(cp, "a") as f:
                        f.write(json.dumps(e) + "\n")
                    cache[k] = e
                    break
                except Exception as ex:
                    print(f"retry {n.summary_id}: {ex}", file=sys.stderr)
                    time.sleep(5)
            print(f"[posthoc {extractor} on {writer} {style}] {i + 1}/{len(notes)} ({time.time() - t0:.0f}s)", flush=True)


def parse_posthoc(extractor, writer, style, parsed, specs, notes):
    model = L.MODELS[extractor]
    cache = _load_cache(OUT / f"posthoc_cache_{extractor}.jsonl")
    links, diag = defaultdict(dict), defaultdict(int)
    for n in notes:
        cl = parsed.get((style, n.summary_id), [])
        if not cl:
            continue
        pool = scope_pool("S2", specs[n.episode_id], n)
        r = cache.get(key_of(model, L.OPTIONS, L.build_prompt(n, [{"id": c["id"], "text": c["text"]} for c in cl], pool)))
        if r is None:
            diag["missing"] += 1
            continue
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
                    continue
                rid, rel = str(it.get("source_record_id", "")).strip(), str(it.get("relation", "")).strip().upper()
                if rid in valid and rel in ("DIRECT", "POSSIBLE"):
                    prev = links[cids[k]].get(rid)
                    links[cids[k]][rid] = "DIRECT" if "DIRECT" in (prev, rel) else "POSSIBLE"
                else:
                    diag["dropped"] += 1
    return links, dict(diag)


# ============================================================ evaluation
def eval_new(pred: dict[str, set[str]], new_sums, raw, specs, rep="claim_bullets"):
    """Frozen evaluate() on the new notes; same patch mechanism as learned_provenance_extraction.eval_graph."""
    if rep == "note_session":
        res = R.evaluate("note_session", raw, specs, new_sums, "strict")["summary"]
    else:
        orig = R.build_episode_units

        def patched(r_, ep_id, notes, vals, inv, mode):
            units = R.build_units("claim_bullets", ep_id, notes, vals, inv, mode)
            for u in units:
                p = sorted(pred.get(u["id"], set()))
                u["parents"], u["revoked"] = p, bool(set(p) & inv)
            return units

        R.build_episode_units = patched
        try:
            res = R.evaluate("claim_bullets", raw, specs, new_sums, "strict")["summary"]
        finally:
            R.build_episode_units = orig
    c = res["counts"]
    return {"RSR": res["RSR"]["est"], "RSR_ci": res["RSR"]["ci95"], "collateral": res["global_collateral"], "benign_preservation": res["BMP"]["est"],
            "vlps": res["collateral_per_revoked_stale"], "inv_visible": c.get("inv_visible", 0), "inv": c.get("inv", 0),
            "val_hidden": c.get("val_hidden", 0), "val": c.get("val", 0), "links": res["links"]}


def report() -> None:
    raw, raw_by, specs, sums, notes = load()
    rec_entity = {r.record_id: r.entity for s in specs.values() for r in s.records}
    rows, diags, saved = [], {}, {}
    for writer in ("qwen", "llama"):
        if not (OUT / f"writer_cache_{writer}.jsonl").exists():
            continue
        parsed, wd = parse_writer(writer)
        diags[f"writer:{writer}"] = wd
        for style in STYLES:
            cbn = {n.summary_id: parsed.get((style, n.summary_id), []) for n in notes}
            if not any(cbn.values()):
                continue
            new_sums = note_records(cbn, sums)
            ref, pool_ents, inv_of, lex, wt = {}, {}, {}, {}, {}
            expected = retained = 0
            unsupported = 0
            for n in notes:
                spec = specs[n.episode_id]
                vals, inv = R.fact_values(spec), invalid_entities(spec)
                pool = scope_pool("S2", spec, n)
                pe = {r.entity for r in pool}
                note_text = "\n".join(c["text"] for c in cbn[n.summary_id])
                # content retention: facts stated in session t (pre-change value) still stated in the note
                exp = {r.entity for r in spec.records if r.session_index == n.session_index and r.entity in vals and r.value == vals[r.entity]
                       and r.kind in ("assertion", "dependent_assertion")}
                ment = R.mentions(note_text, vals, "strict")
                expected += len(exp); retained += len(exp & ment)
                unsupported += len({e for e in ment if e not in pe})
                for c in cbn[n.summary_id]:
                    ref[c["id"]] = R.mentions(c["text"], vals, "strict")
                    pool_ents[c["id"]], inv_of[c["id"]] = pe, inv
                    lex[c["id"]] = {r.entity for r in pool if r.value and len(r.value.strip()) >= 4 and r.value.strip().lower() not in ("none", "deleted")
                                    and contains(c["text"], r.value, "strict")}
                    wt[c["id"]] = {rec_entity[s] for s in c["sources"]}
            graphs = {"Reference (value-anchored)": ref, "Write-time": wt, "Lexical": lex}
            for ex in ("qwen", "llama"):
                if not (OUT / f"posthoc_cache_{ex}.jsonl").exists():
                    continue
                links, pd = parse_posthoc(ex, writer, style, parsed, specs, notes)
                if pd.get("missing", 0) >= len(notes) - 1:
                    continue
                diags[f"posthoc:{ex}:{writer}:{style}"] = pd
                graphs[f"Post-hoc {NAMES[ex]} strict"] = L.to_entities(links, rec_entity, {"DIRECT"})
                graphs[f"Post-hoc {NAMES[ex]} recall-first"] = L.to_entities(links, rec_entity, {"DIRECT", "POSSIBLE"})
            if "Post-hoc Qwen recall-first" in graphs and "Post-hoc Llama recall-first" in graphs:
                q, l_ = graphs["Post-hoc Qwen recall-first"], graphs["Post-hoc Llama recall-first"]
                graphs["Post-hoc union-recall"] = {c: q.get(c, set()) | l_.get(c, set()) for c in set(q) | set(l_)}
            T = {(c, e) for c, es in ref.items() for e in es}
            Tinv = {(c, e) for (c, e) in T if e in inv_of[c]}
            Tav = {(c, e) for (c, e) in T if e in pool_ents[c]}
            n_claims = len(ref)
            for name, g in graphs.items():
                P = {(c, e) for c, es in g.items() for e in es}
                tp = len(P & T)
                rec = tp / len(T) if T else None
                prec = tp / len(P) if P else None
                ev = eval_new(g, new_sums, raw, specs)
                rows.append({"writer": writer, "style": style, "method": name, "claims": n_claims, "retained": retained, "expected": expected,
                             "retention": retained / expected if expected else None, "ref_links": len(T), "predicted": len(P), "tp": tp,
                             "recall": rec, "precision": prec, "f1": (2 * rec * prec / (rec + prec)) if rec and prec else 0.0,
                             "stale_link_recall": len(P & Tinv) / len(Tinv) if Tinv else None, "stale_links": len(Tinv),
                             "source_unavailable": len(T - Tav), "provenance_miss": len(Tav - P), "false_positive": len(P - T),
                             "unsupported_value_mentions": unsupported, **ev, "pass": ev["RSR"] is not None and ev["RSR"] <= TOL})
            ev = eval_new({}, new_sums, raw, specs, rep="note_session")
            rows.append({"writer": writer, "style": style, "method": "Coarse whole-note (session)", "claims": n_claims, "retained": retained, "expected": expected,
                         "retention": retained / expected if expected else None, **ev, "pass": ev["RSR"] is not None and ev["RSR"] <= TOL})
            saved[f"{writer}:{style}"] = {"claims": cbn, "graphs": {k: {c: sorted(v) for c, v in g.items()} for k, g in graphs.items()}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(json.dumps({"rows": rows, "diagnostics": diags, "git_commit": git_commit(REPO_ROOT)}, indent=1, default=list))
    (OUT / "claims_and_provenance.json").write_text(json.dumps(saved, indent=1, default=list))
    write_md(rows, diags)
    plots(rows)
    print((OUT / "results.md").read_text())


def _f(x, d=3):
    return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def write_md(rows, diags):
    M = ["# Write-time vs post-hoc provenance: results", "",
         "Reference = value-anchored controlled reference (the frozen value-matching procedure applied to the new claims). Revocation = frozen Part 1 "
         "evaluator (strict matcher) on the new notes. Source scope S2 (sessions 0..t). Exploratory local models; not official MEME results.", "",
         "## Main comparison", "",
         "| Writer | Style | Method | Retention | Ref links | Predicted | Recall | Precision | F1 | Stale-link recall | RSR [95% CI] | Stale visible | Collateral | Valid hidden | Benign pres. | Valid lost / stale removed | ≤ 0.028 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        ci = f" [{r['RSR_ci'][0]:.2f}, {r['RSR_ci'][1]:.2f}]" if r.get("RSR_ci") and r["RSR_ci"][0] is not None else ""
        M.append(f"| {NAMES[r['writer']]} | {r['style']} | {r['method']} | {r['retained']}/{r['expected']} = {_f(r['retention'])} | {r.get('ref_links', '–')} | {r.get('predicted', '–')} | "
                 f"{_f(r.get('recall'))} | {_f(r.get('precision'))} | {_f(r.get('f1'))} | {_f(r.get('stale_link_recall'))} | {_f(r['RSR'])}{ci} | {r['inv_visible']}/{r['inv']} | "
                 f"{_f(r['collateral'])} | {r['val_hidden']}/{r['val']} | {_f(r['benign_preservation'])} | {_f(r['vlps'], 2)} | {'PASS' if r['pass'] else 'FAIL'} |")
    M += ["", "## Error decomposition (reference links)", "", "| Writer | Style | Method | Memory omission (facts) | Source unavailable | Provenance miss | False positive |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        if "provenance_miss" in r and r["method"] != "Reference (value-anchored)":
            M.append(f"| {NAMES[r['writer']]} | {r['style']} | {r['method']} | {r['expected'] - r['retained']} | {r['source_unavailable']} | {r['provenance_miss']} | {r['false_positive']} |")
    M += ["", "## Diagnostics", "", "```", json.dumps(diags, indent=1, default=list), "```", ""]
    (OUT / "results.md").write_text("\n".join(M))


def plots(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    PLOTS.mkdir(parents=True, exist_ok=True)
    writers = sorted({r["writer"] for r in rows}, key=lambda w: 0 if w == "qwen" else 1)
    col = {"Write-time": "#2A78D6", "Post-hoc Qwen recall-first": "#2E7D4F", "Post-hoc Llama recall-first": "#6B4FA0", "Post-hoc union-recall": "#A63D32",
           "Lexical": "#8C9BB0", "Reference (value-anchored)": "#1F2A44", "Coarse whole-note (session)": "#EB6834"}
    get = lambda w, m, s, k: next((r[k] for r in rows if r["writer"] == w and r["method"] == m and r["style"] == s), None)
    for fname, key, methods, yl, title in (
            ("recall_vs_transformation.png", "recall", ["Write-time", "Post-hoc Qwen recall-first", "Post-hoc Llama recall-first", "Post-hoc union-recall", "Lexical"], "Link recall vs reference", "Provenance recall vs transformation"),
            ("rsr_vs_transformation.png", "RSR", ["Write-time", "Post-hoc Qwen recall-first", "Post-hoc Llama recall-first", "Post-hoc union-recall", "Lexical", "Reference (value-anchored)", "Coarse whole-note (session)"], "Residual stale rate", "Downstream security vs transformation")):
        fig, axs = plt.subplots(1, len(writers), figsize=(5.6 * len(writers), 4.3), squeeze=False)
        for ax, w in zip(axs[0], writers):
            for m in methods:
                ys = [get(w, m, s, key) for s in STYLES]
                if any(y is not None for y in ys):
                    ax.plot(STYLES, [y if y is not None else float("nan") for y in ys], marker="o", color=col[m], label=m, lw=2)
            if key == "RSR":
                ax.axhline(TOL, color="#5B6573", ls="--", lw=1); ax.text(0, TOL + 0.003, "threshold 0.028", fontsize=7.5, color="#5B6573")
            else:
                ax.axhline(0.96, color="#5B6573", ls="--", lw=1); ax.set_ylim(0, 1.05)
            ax.set_title(f"{NAMES[w]} writer", fontsize=10); ax.set_ylabel(yl); ax.grid(alpha=0.3)
        axs[0][0].legend(fontsize=7.5)
        fig.suptitle(title, fontsize=11); fig.tight_layout(); fig.savefig(PLOTS / fname, dpi=200); plt.close(fig)
    # scatter
    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    mk = {"T1": "o", "T2": "s", "T3": "D"}
    for r in rows:
        if r["method"] in ("Write-time", "Post-hoc union-recall", "Post-hoc Qwen recall-first", "Lexical", "Reference (value-anchored)", "Coarse whole-note (session)") and r["RSR"] is not None:
            ax.scatter(r["collateral"], r["RSR"], color=col[r["method"]], marker=mk[r["style"]], s=55, alpha=0.9 if r["writer"] == "qwen" else 0.5, zorder=3)
    for m, c in col.items():
        ax.scatter([], [], color=c, label=m)
    for s, m_ in mk.items():
        ax.scatter([], [], color="k", marker=m_, label=s)
    ax.axhline(TOL, color="#5B6573", ls="--", lw=1)
    ax.set_xlabel("Collateral loss"); ax.set_ylabel("Residual stale rate"); ax.legend(fontsize=7, ncol=2); ax.grid(alpha=0.3)
    ax.set_title("Security vs collateral (marker = transformation; faded = Llama writer)", fontsize=10)
    fig.tight_layout(); fig.savefig(PLOTS / "security_vs_collateral.png", dpi=200); plt.close(fig)
    # decomposition
    sel = [r for r in rows if r["method"] in ("Write-time", "Post-hoc union-recall", "Lexical") and "provenance_miss" in r]
    if sel:
        fig, ax = plt.subplots(figsize=(12, 4.6))
        short = {"Write-time": "Write", "Post-hoc union-recall": "Union", "Lexical": "Lex"}
        lab = [f"{NAMES[r['writer']]} {r['style']}\n{short[r['method']]}" for r in sel]
        a = [r["expected"] - r["retained"] for r in sel]; b = [r["source_unavailable"] for r in sel]; c = [r["provenance_miss"] for r in sel]; d = [r["false_positive"] for r in sel]
        x = range(len(sel)); w_ = 0.38
        ax.bar([i - w_ / 2 for i in x], a, w_, color="#C9D3E0", label="Memory omission (facts not written)")
        ax.bar([i - w_ / 2 for i in x], b, w_, bottom=a, color="#8C9BB0", label="Source unavailable")
        ax.bar([i - w_ / 2 for i in x], c, w_, bottom=[p + q for p, q in zip(a, b)], color="#A63D32", label="Provenance miss")
        ax.bar([i + w_ / 2 for i in x], d, w_, color="#EB6834", label="False-positive links")
        ax.set_xticks(list(x)); ax.set_xticklabels(lab, fontsize=7); ax.legend(fontsize=8); ax.set_ylabel("Count"); ax.grid(axis="y", alpha=0.3)
        ax.set_title("Error decomposition by transformation", fontsize=10.5)
        fig.tight_layout(); fig.savefig(PLOTS / "error_decomposition.png", dpi=200); plt.close(fig)


def example():
    raw, raw_by, specs, sums, notes = load()
    n = next(x for x in notes if x.summary_id == "pl_006:s3")
    OUT.mkdir(parents=True, exist_ok=True)
    for st in STYLES:
        (OUT / f"writer_prompt_{st}_pl_006_s3.txt").write_text(writer_prompt(st, raw_by["pl_006"], specs["pl_006"], n))
    print(writer_prompt("T3", raw_by["pl_006"], specs["pl_006"], n))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--example", action="store_true")
    ap.add_argument("--write", choices=list(L.MODELS))
    ap.add_argument("--styles", default="T1,T2,T3")
    ap.add_argument("--posthoc", choices=list(L.MODELS))
    ap.add_argument("--writer", choices=list(L.MODELS))
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    if a.example:
        example()
    if a.write:
        write(a.write, a.styles.split(","))
    if a.posthoc:
        posthoc(a.posthoc, a.writer)
    if a.report:
        report()
    return 0


if __name__ == "__main__":
    sys.exit(main())
