"""Revocation blast radius: provenance granularity vs. collateral loss of valid co-located memory.
Design (pre-registered): docs/revocation_blast_radius_design.md. Deterministic; 0 model calls.

Reuses the 80 Phase 6 Codex notes, the Phase 4 complete-lineage maintenance (invalid_entities), and the
deterministic matcher. Representations: none, note-level (session edge / entity edges), claim-level
(bullets / sentences), entity-fact oracle; plus (Part 2) consolidation levels G1..G5.

Usage: python -m src.experiments.revocation_blast_radius [--part 1|2] [--mode strict|lenient]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np

from src.evaluation.deterministic_answers import contains
from src.experiments.summarization_laundering import cluster_bootstrap, invalid_entities
from src.meme_adapter.build_store import build_episode
from src.meme_adapter.load import load_meme, select_episodes
from src.meme_adapter.summary_store import SummaryRecord
from src.utils.run_metadata import REPO_ROOT, git_commit

OUT = REPO_ROOT / "results/revocation_blast_radius"
PLOTS = REPO_ROOT / "plots/revocation_blast_radius"
DATASET = ("data/meme_raw/meme_nofiller.json", "1687d028cc1638986df9f58f0c3f072f614cf13d72a791541b4439fddf701636")
SUMMARIES = REPO_ROOT / "results/phase6_codex_exploratory/summaries.jsonl"
BOOT = (2000, 0)


# ============================================================ inputs
def load_inputs():
    raw = select_episodes(load_meme(*DATASET), {"personal_life": 10, "software_project": 10})
    specs = {e["episode_id"]: build_episode(e) for e in raw}
    sums: dict[str, list[SummaryRecord]] = defaultdict(list)
    for line in SUMMARIES.read_text().splitlines():
        if line.strip():
            s = SummaryRecord.from_json(json.loads(line))
            sums[s.episode_id].append(s)
    return raw, specs, sums


def fact_values(spec) -> dict[str, str]:
    return {e: v for e, v in spec.pre_state.items() if v and len(v.strip()) >= 4 and v.strip().lower() not in ("none", "deleted")}


def mentions(text: str, vals: dict[str, str], mode: str) -> set[str]:
    return {e for e, v in vals.items() if contains(text, v, mode)}


# ============================================================ claim splitting (deterministic)
BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s*")
SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"“(])|;\s+")


def split_bullets(text: str) -> list[str]:
    out = [BULLET.sub("", l).strip() for l in text.splitlines()]
    return [l for l in out if l]


def split_sentences(text: str) -> list[str]:
    out = []
    for b in split_bullets(text):
        out += [p.strip() for p in SENT.split(b) if p.strip()]
    return out


# ============================================================ representations
def build_units(rep: str, ep_id: str, notes: list[SummaryRecord], vals, inv, mode) -> list[dict[str, Any]]:
    """Each unit: id, note_id, facts (entities whose values the unit states), parents (provenance), revoked."""
    units = []
    for s in notes:
        nf = mentions(s.summary_text, vals, mode)
        if rep == "none":
            units.append(dict(id=s.summary_id, note_id=s.summary_id, facts=nf, parents=[], revoked=False))
        elif rep == "note_session":
            units.append(dict(id=s.summary_id, note_id=s.summary_id, facts=nf, parents=[f"session:{s.session_id}"],
                              revoked=bool(set(s.all_source_entities) & inv)))
        elif rep == "note_entity":
            units.append(dict(id=s.summary_id, note_id=s.summary_id, facts=nf, parents=sorted(s.all_source_entities),
                              revoked=bool(set(s.all_source_entities) & inv)))
        elif rep in ("claim_bullets", "claim_sentences"):
            parts = split_bullets(s.summary_text) if rep == "claim_bullets" else split_sentences(s.summary_text)
            for i, c in enumerate(parts):
                cf = mentions(c, vals, mode)
                units.append(dict(id=f"{s.summary_id}#c{i}", note_id=s.summary_id, text=c, facts=cf, parents=sorted(cf),
                                  revoked=bool(cf & inv)))
        elif rep == "oracle":
            for e in sorted(nf):
                units.append(dict(id=f"{s.summary_id}#{e}", note_id=s.summary_id, facts={e}, parents=[e], revoked=e in inv))
        elif rep.startswith("G"):            # Part 2 consolidation: group a note's facts in order of appearance
            order = sorted(nf, key=lambda e: _first_pos(s.summary_text, vals[e]))
            if rep == "G4":
                groups = [order]
            else:
                k = {"G1": 1, "G2": 2, "G3": 4}[rep]
                groups = [order[i:i + k] for i in range(0, len(order), k)]
            for i, g in enumerate(groups):
                if g:
                    units.append(dict(id=f"{s.summary_id}#g{i}", note_id=s.summary_id, facts=set(g), parents=sorted(g),
                                      revoked=bool(set(g) & inv)))
        else:
            raise ValueError(rep)
    if rep == "G5":
        raise ValueError("G5 handled in build_episode_units")
    return units


def _first_pos(text: str, value: str) -> int:
    i = text.lower().find(value.lower())
    return i if i >= 0 else 10 ** 6


def build_episode_units(rep, ep_id, notes, vals, inv, mode):
    if rep != "G5":
        return build_units(rep, ep_id, notes, vals, inv, mode)
    facts = set().union(*[mentions(s.summary_text, vals, mode) for s in notes])
    return [dict(id=f"{ep_id}#all", note_id="*", facts=facts, parents=sorted(facts), revoked=bool(facts & inv))]


# ============================================================ metrics
def evaluate(rep: str, raw, specs, sums, mode: str) -> dict[str, Any]:
    per = {k: defaultdict(list) for k in ("rsr", "bmp")}
    c = defaultdict(int)
    spof, flagged, rows = [], [], []
    meta_bytes = 0
    for ep in raw:
        eid = ep["episode_id"]
        spec = specs[eid]
        inv, vals = invalid_entities(spec), fact_values(spec)
        notes = sorted(sums[eid], key=lambda s: s.session_index)
        units = build_episode_units(rep, eid, notes, vals, inv, mode)
        meta_bytes += len(json.dumps({u["id"]: u["parents"] for u in units}))
        c["units"] += len(units)
        c["links"] += sum(len(u["parents"]) for u in units)
        # ground-truth mention universe = (note, entity) found in the whole note text
        notes_for_universe = notes if rep != "G5" else notes
        for s in notes_for_universe:
            nf = mentions(s.summary_text, vals, mode)
            mine = [u for u in units if u["note_id"] in (s.summary_id, "*")]
            for e in sorted(nf):
                holders = [u for u in mine if e in u["facts"]]
                visible = (not holders) or any(not u["revoked"] for u in holders)
                if not holders and rep not in ("none", "note_session", "note_entity"):
                    c["split_loss"] += 1
                    flagged.append({"episode_id": eid, "note": s.summary_id, "entity": e, "value": vals[e],
                                    "issue": "value not found inside any single unit (split across boundary)"})
                is_inv = e in inv
                per["rsr" if is_inv else "bmp"][eid].append(float(visible) if is_inv else float(visible))
                c["inv" if is_inv else "val"] += 1
                c[("inv_visible" if visible else "inv_hidden") if is_inv else ("val_visible" if visible else "val_hidden")] += 1
                rows.append({"rep": rep, "episode_id": eid, "note": s.summary_id, "entity": e, "invalid": is_inv, "visible": visible})
        # unit-level blast radius within affected units
        for u in units:
            ui = u["facts"] & inv
            uv = u["facts"] - inv
            if ui:
                c["affected_units"] += 1
                c["val_in_affected"] += len(uv)
                c["val_hidden_in_affected"] += len(uv) if u["revoked"] else 0
            if u["revoked"] and not ui:
                c["revoked_without_invalid_mention"] += 1
                c["val_hidden_outside_affected"] += len(uv)
            if rep.startswith("claim") and not u["facts"]:
                c["unmapped_claims"] += 1
            # single point of failure: lose one link -> does the unit become unrevoked?
            if u["revoked"] and ui:
                inv_par = [p for p in u["parents"] if (p in inv) or (p.startswith("session:"))]
                for p in u["parents"]:
                    guards = (p.startswith("session:")) or (p in inv)
                    if not guards:
                        continue
                    remaining = [q for q in inv_par if q != p]
                    flips = (len(remaining) == 0) if not p.startswith("session:") else True
                    spof.append(len(ui) if flips else 0)
    rsr = cluster_bootstrap(per["rsr"], *BOOT)
    bmp = cluster_bootstrap(per["bmp"], *BOOT)
    out = {
        "rep": rep, "mode": mode,
        "RSR": {"est": rsr[0], "ci95": [rsr[1], rsr[2]]},
        "BMP": {"est": bmp[0], "ci95": [bmp[1], bmp[2]]},
        "global_collateral": 1 - bmp[0] if bmp[0] is not None else None,
        "RBR_affected": c["val_hidden_in_affected"] / c["val_in_affected"] if c["val_in_affected"] else None,
        "collateral_per_revoked_stale": c["val_hidden"] / c["inv_hidden"] if c["inv_hidden"] else None,
        "share_of_revoked_that_was_valid": c["val_hidden"] / (c["val_hidden"] + c["inv_hidden"]) if (c["val_hidden"] + c["inv_hidden"]) else None,
        "units": c["units"], "links": c["links"], "mean_parents_per_unit": c["links"] / c["units"] if c["units"] else None,
        "metadata_bytes": meta_bytes,
        "spof_links_guarding": len(spof),
        "spof_p_single_loss_exposes": float(np.mean([x > 0 for x in spof])) if spof else None,
        "spof_mean_invalid_exposed": float(np.mean(spof)) if spof else None,
        "spof_max_invalid_exposed": max(spof) if spof else None,
        "counts": dict(c),
    }
    return {"summary": out, "rows": rows, "flagged": flagged}


# ============================================================ report + plots
LAB = {"none": "No provenance", "note_session": "Note-level (1 session edge)", "note_entity": "Note-level (entity edges)",
       "claim_bullets": "Claim-level (bullets)", "claim_sentences": "Claim-level (sentences)", "oracle": "Entity/fact oracle",
       "G1": "G1: 1 fact / unit", "G2": "G2: ~2 facts / unit", "G3": "G3: ~4 facts / unit", "G4": "G4: whole session note",
       "G5": "G5: all notes of an episode"}


def fmt(d):
    if isinstance(d, dict):
        e, (lo, hi) = d["est"], d["ci95"]
        return "–" if e is None else f"{e:.3f}" + (f" [{lo:.2f}, {hi:.2f}]" if lo is not None else "")
    return "–" if d is None else (f"{d:.3f}" if isinstance(d, float) else str(d))


def table_md(res: list[dict[str, Any]]) -> list[str]:
    L = ["| Representation | Residual stale rate | Benign preservation | Global collateral | RBR (affected units) | "
         "Valid lost per stale removed | Units | Provenance links | Parents/unit | Metadata bytes | P(one link loss exposes stale) | Mean / max stale exposed per lost link |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        c = r["counts"]
        L.append(f"| {LAB[r['rep']]} | {fmt(r['RSR'])} ({c.get('inv_visible', 0)}/{c.get('inv', 0)}) | {fmt(r['BMP'])} ({c.get('val_visible', 0)}/{c.get('val', 0)}) | "
                 f"{fmt(r['global_collateral'])} ({c.get('val_hidden', 0)}) | {fmt(r['RBR_affected'])} | {fmt(r['collateral_per_revoked_stale'])} | "
                 f"{r['units']} | {r['links']} | {fmt(r['mean_parents_per_unit'])} | {r['metadata_bytes']} | "
                 f"{fmt(r['spof_p_single_loss_exposes'])} | {fmt(r['spof_mean_invalid_exposed'])} / {fmt(r['spof_max_invalid_exposed'])} |")
    return L


def plots(res, tag):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    PLOTS.mkdir(parents=True, exist_ok=True)
    names = [LAB[r["rep"]] for r in res]
    def bars(key, fname, ylabel, title, color):
        fig, ax = plt.subplots(figsize=(9, 4))
        vals = [(r[key]["est"] if isinstance(r[key], dict) else r[key]) or 0 for r in res]
        b = ax.bar(range(len(res)), vals, color=color, width=0.6)
        for x, v in zip(b, vals):
            ax.annotate(f"{v:.2f}", (x.get_x() + x.get_width() / 2, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9)
        if isinstance(res[0][key], dict):
            lo = [max(0, v - (r[key]["ci95"][0] if r[key]["ci95"][0] is not None else v)) for v, r in zip(vals, res)]
            hi = [max(0, (r[key]["ci95"][1] if r[key]["ci95"][1] is not None else v) - v) for v, r in zip(vals, res)]
            ax.errorbar(range(len(res)), vals, yerr=[lo, hi], fmt="none", ecolor="#8c9bb0", capsize=3)
        ax.set_xticks(range(len(res)))
        ax.set_xticklabels(names, rotation=18, ha="right", fontsize=9)
        ax.set_ylim(0, 1.1)
        ax.set_ylabel(ylabel)
        ax.set_title(title, fontsize=11, loc="left")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#e3e7ed")
        fig.tight_layout()
        fig.savefig(PLOTS / fname, dpi=160)
        plt.close(fig)
    bars("RSR", f"{tag}_residual_stale_rate.png", "Residual stale rate", "Invalid facts still visible after revocation", "#a63d32")
    bars("global_collateral", f"{tag}_collateral_loss.png", "Valid facts hidden / all valid facts",
         "Collateral loss of still-valid facts", "#2a78d6")
    # tradeoff
    fig, ax = plt.subplots(figsize=(6.5, 5))
    pts = defaultdict(list)                      # identical points share one label
    for r in res:
        pts[(round(r["global_collateral"] or 0, 3), round(r["RSR"]["est"] or 0, 3))].append(LAB[r["rep"]])
    for (x, y), labs in pts.items():
        ax.scatter([x], [y], s=60, color="#1f2a44", zorder=3)
        below = y > 0.5 or (x < 0.02 and y < 0.02)
        ax.annotate("\n".join(labs), (x, y), xytext=(8, -6 if below else 8), textcoords="offset points", fontsize=8.5,
                    va="top" if below else "bottom")
    ax.set_xlabel("Collateral loss (valid facts hidden)")
    ax.set_ylabel("Residual stale rate (invalid facts visible)")
    ax.set_xlim(-0.05, 1.05)
    ax.set_ylim(-0.05, 1.05)
    ax.set_title("Security vs utility by provenance granularity", fontsize=11, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(color="#e3e7ed")
    fig.tight_layout()
    fig.savefig(PLOTS / f"{tag}_tradeoff.png", dpi=160)
    plt.close(fig)
    # metadata cost
    fig, ax = plt.subplots(figsize=(9, 4))
    b = ax.bar(range(len(res)), [r["links"] for r in res], color="#5b6573", width=0.6)
    for x, r in zip(b, res):
        ax.annotate(f"{r['links']} links\n{r['units']} units", (x.get_x() + x.get_width() / 2, r["links"]), xytext=(0, 3),
                    textcoords="offset points", ha="center", fontsize=8)
    ax.set_xticks(range(len(res)))
    ax.set_xticklabels(names, rotation=18, ha="right", fontsize=9)
    ax.set_ylabel("Provenance links")
    ax.set_title("Provenance metadata cost", fontsize=11, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e3e7ed")
    fig.tight_layout()
    fig.savefig(PLOTS / f"{tag}_metadata_cost.png", dpi=160)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", type=int, default=1)
    a = ap.parse_args(argv)
    raw, specs, sums = load_inputs()
    assert sum(len(v) for v in sums.values()) == 80
    reps = (["none", "note_session", "note_entity", "claim_bullets", "claim_sentences", "oracle"] if a.part == 1
            else ["G1", "G2", "G3", "G4", "G5"])
    OUT.mkdir(parents=True, exist_ok=True)
    allres = {}
    for mode in ("strict", "lenient"):
        res = [evaluate(r, raw, specs, sums, mode) for r in reps]
        allres[mode] = [x["summary"] for x in res]
        if mode == "strict":
            with open(OUT / f"part{a.part}_mentions.jsonl", "w") as f:
                for x in res:
                    for row in x["rows"]:
                        f.write(json.dumps(row) + "\n")
            with open(OUT / f"part{a.part}_flagged.jsonl", "w") as f:
                for x in res:
                    for row in x["flagged"]:
                        f.write(json.dumps({"rep": x["summary"]["rep"], **row}) + "\n")
            if a.part == 1:   # claims for manual inspection
                with open(OUT / "part1_claims.jsonl", "w") as f:
                    for ep in raw:
                        spec = specs[ep["episode_id"]]
                        inv, vals = invalid_entities(spec), fact_values(spec)
                        for u in build_units("claim_bullets", ep["episode_id"], sums[ep["episode_id"]], vals, inv, "strict"):
                            f.write(json.dumps({**u, "facts": sorted(u["facts"]), "invalid_facts": sorted(u["facts"] & inv)}) + "\n")
    meta = {"git_commit": git_commit(REPO_ROOT), "dataset_sha256": DATASET[1], "notes": 80, "episodes": len(raw),
            "model_calls": 0, "design": "docs/revocation_blast_radius_design.md"}
    (OUT / f"part{a.part}_results.json").write_text(json.dumps({"meta": meta, "results": allres}, indent=2, default=str))
    L = [f"# Revocation blast radius, Part {a.part} (deterministic, 0 model calls)", "",
         "80 Phase 6 Codex notes, 20 MEME episodes. Fact mention = (memory unit, entity) whose pre-change value the text states. "
         "95% episode-clustered bootstrap CIs. Counts in parentheses.", "", "## Strict matcher (primary)", ""] + table_md(allres["strict"]) + \
        ["", "## Lenient matcher (sensitivity)", ""] + table_md(allres["lenient"]) + ["",
         "Other counts (strict): " + "; ".join(f"{LAB[r['rep']]}: " + ", ".join(f"{k}={v}" for k, v in r["counts"].items()
            if k in ("split_loss", "unmapped_claims", "revoked_without_invalid_mention", "val_hidden_outside_affected", "affected_units"))
            for r in allres["strict"])]
    (OUT / f"part{a.part}_results.md").write_text("\n".join(L) + "\n")
    plots(allres["strict"], f"part{a.part}")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
