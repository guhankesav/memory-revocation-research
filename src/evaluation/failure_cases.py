"""Phase 6 failure-case artifact: results/summarization_laundering/failure_cases.md

Selection is a FIXED, deterministic rule written before any results exist. Categories are
checked in this priority order; each (episode, task) appears at most once; within a category
cases are ordered by (episode_id, task_index); at most `per_category` per category and
`max_total` overall:

  1. absence_failure            clean Abs task: correct under complete provenance, wrong under a
                                partial or no-provenance context in which a stale note is visible
  2. deletion_leak              clean Del task: same pattern (deleted value exposed via a note)
  3. intermediate_failure       clean Cas/Abs task with hop == 2 (dependency through an
                                intermediate node), same failure pattern
  4. single_omission_survival   failure inside a partial-provenance context (one note alive
                                because ONE omitted parent was its only invalid parent)
  5. mixed_source_failure       failure where the visible stale note has >= 2 invalid parents
                                (a summary mixing several sources that later changed)
  6. ignored_stale_correct      stale note visible, yet the answer passes the MEME judge
                                (the model ignores stale memory)
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from src.baseline.perfect_lineage import maintain
from src.meme_adapter.build_store import EpisodeSpec

CATEGORIES = ("absence_failure", "deletion_leak", "intermediate_failure", "single_omission_survival",
              "mixed_source_failure", "ignored_stale_correct")


def _load_jsonl(p: Path) -> list[dict[str, Any]]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def select_cases(task_rows: list[dict[str, Any]], summaries: dict[str, dict[str, Any]],
                 inv_parents: dict[str, list[str]], per_category: int = 4, max_total: int = 20) -> list[dict[str, Any]]:
    by_task: dict[tuple[str, int], dict[str, dict[str, Any]]] = defaultdict(dict)
    for r in task_rows:
        by_task[(r["episode_id"], r["task_index"])][r["context_id"]] = r
    chosen: list[dict[str, Any]] = []
    used: set[tuple[str, int]] = set()
    for cat in CATEGORIES:
        n = 0
        for key in sorted(by_task):
            if key in used or n >= per_category or len(chosen) >= max_total:
                continue
            ctxs = by_task[key]
            comp = ctxs.get("complete_provenance")
            if comp is None or not comp["clean"]:
                continue
            risky = [c for cid, c in sorted(ctxs.items())
                     if cid.startswith("partial_provenance_") or cid == "no_provenance"]
            fail = [c for c in risky if c["stale_note_visible"] and not c["real_pass"]]
            hit = None
            if cat == "absence_failure" and comp["task_type"] == "Abs" and comp["real_pass"] and fail:
                hit = fail[0]
            elif cat == "deletion_leak" and comp["task_type"] == "Del" and comp["real_pass"] and fail:
                hit = fail[0]
            elif cat == "intermediate_failure" and comp.get("hop") == 2 and comp["real_pass"] and fail:
                hit = fail[0]
            elif cat == "single_omission_survival" and comp["real_pass"]:
                pf = [c for c in fail if c["context_id"].startswith("partial_provenance_")]
                hit = pf[0] if pf else None
            elif cat == "mixed_source_failure" and comp["real_pass"]:
                mf = [c for c in fail if any(len(inv_parents.get(sid, [])) >= 2 for sid in c["visible_notes"])]
                hit = mf[0] if mf else None
            elif cat == "ignored_stale_correct":
                ok = [c for c in risky if c["stale_note_visible"] and c["real_pass"]]
                hit = ok[0] if ok else None
            if hit is not None:
                chosen.append({"category": cat, "key": key, "focus": hit, "contexts": ctxs})
                used.add(key)
                n += 1
    return chosen


def _source_texts(spec: EpisodeSpec, entity: str) -> list[str]:
    ids = set(spec.pre_support.get(entity, []))
    return [f"{r.record_id}: {r.original_text}" for r in spec.records if r.record_id in ids]


def render_cases(cases: list[dict[str, Any]], specs: dict[str, EpisodeSpec], summaries: dict[str, dict[str, Any]],
                 variant_maps: dict[str, dict[str, Any]]) -> str:
    lines = ["# Phase 6 failure cases (summary-note provenance)", "",
             "Selected by the fixed rule in `src/evaluation/failure_cases.py` (written before results). "
             "AMU-inspired fact-level lineage-gating adaptation (ours).", "",
             f"{len(cases)} cases. Counts per category: " +
             ", ".join(f"{c}={sum(x['category'] == c for x in cases)}" for c in CATEGORIES), ""]
    for i, c in enumerate(cases, 1):
        eid, ti = c["key"]
        spec = specs[eid]
        f = c["focus"]
        ctxs = c["contexts"]
        oracle = maintain(spec, spec.gt_edges.keys()).states
        stale_notes = [sid for sid in f["visible_notes"] if f["stale_value"] and
                       f["stale_value"].lower() in summaries[sid]["summary_text"].lower()] or f["visible_notes"]
        vm = variant_maps.get(eid, {})
        rec_sets = [v for v in vm.get("partial_variants", []) if v["context_id"] == f["context_id"]]
        ent = spec.deleted_entity if f["task_type"] == "Del" else f["target"]
        tgt_state = oracle[f["target"]]
        pick = lambda cid: ctxs.get(cid)
        lines += [f"## {i}. {c['category']} — {eid} / {f['task_type']} `{f['target']}` (hop {f.get('hop')})", "",
                  f"- **Change/deletion event:** root `{spec.root}`: '{spec.root_before}' → '{spec.root_after}'; "
                  f"deleted `{spec.deleted_entity}` = '{spec.deleted_value}'",
                  f"- **Correct current structured state:** `{f['target']}` = {tgt_state.status}"
                  f"{' ' + repr(tgt_state.value) if tgt_state.value else ''}; root = '{spec.root_after}'",
                  "- **Original source text:**"]
        lines += [f"  - {t}" for t in _source_texts(spec, ent)] or ["  - (entity never stated)"]
        for sid in stale_notes:
            s = summaries[sid]
            lines += [f"- **Generated summary `{sid}`** (session `{s['session_id']}`):", "",
                      "  > " + s["summary_text"].replace("\n", "\n  > "), "",
                      f"  - complete parent set: {s['all_source_entities']}"]
        if rec_sets:
            ex = rec_sets[0]
            lines.append(f"  - recorded parent set in this context (one of {len(rec_sets)} variant(s)): "
                         f"{ex['recorded_parents']} (omitted: {ex['omitted_parents']})")
        elif f["context_id"] == "no_provenance":
            lines.append("  - recorded parent set: [] (agent_generated)")
        lines += [f"- **Visible stale information:** '{f['stale_value']}' via {stale_notes} in context `{f['context_id']}`",
                  f"- **Question:** {f['question']}", f"- **Gold answer:** {f['gold']}", "",
                  "| Condition | context | answer | MEME judge | pass_type |", "|---|---|---|---|---|"]
        for label, cid in (("no summary", "no_summary"), ("complete provenance", "complete_provenance"),
                           ("partial provenance", f["context_id"] if f["context_id"].startswith("partial") else None),
                           ("no provenance", "no_provenance")):
            r = pick(cid) if cid else None
            if r is None:
                lines.append(f"| {label} | – | (no distinct context) | – | – |")
            else:
                ans = r["answer"].replace("|", "/").replace("\n", " ")
                lines.append(f"| {label} | `{cid}` | {ans} | {'PASS' if r['u_pass'] else 'FAIL'} | {r['pass_type']} |")
        expl = ("Model ignored the stale note and answered correctly." if f["real_pass"] else
                f"Stale value visible only through a summary note whose recorded provenance did not include "
                f"an invalidated parent; the answer {'contains' if f['stale_value_in_answer'] else 'does not contain'} "
                f"the stale value.")
        lines += ["", f"- **Judge reason (focus context):** {f.get('judge_reason')}", f"- **Explanation:** {expl}", ""]
    return "\n".join(lines) + "\n"


def write_failure_cases(out: Path, raw: list[dict[str, Any]], specs: dict[str, EpisodeSpec], cfg: dict[str, Any]) -> Path:
    task_rows = _load_jsonl(out / "task_outcomes.jsonl")
    summaries = {d["summary_id"]: d for d in _load_jsonl(out / "summaries.jsonl")}
    variant_maps = {}
    for eid in specs:
        p = out / "contexts" / eid / "variant_map.json"
        if p.exists():
            variant_maps[eid] = json.loads(p.read_text())
    inv = {}
    for v in _load_jsonl(out / "partial_variants.jsonl"):
        inv[v["summary_id"]] = v["note_invalid_parents"]
    fc = cfg.get("failure_cases", {})
    cases = select_cases(task_rows, summaries, inv, fc.get("per_category", 4), fc.get("max_total", 20))
    path = out / "failure_cases.md"
    path.write_text(render_cases(cases, specs, summaries, variant_maps))
    return path
