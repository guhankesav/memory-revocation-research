"""Revocation blast radius, Part 2: consolidation granularity (design: docs/revocation_blast_radius_design.md §11).

Reuses the Part 1 inputs and helpers unchanged (80 Phase 6 Codex notes, invalid_entities, strict/lenient matcher,
bullet splitter). Deterministic; 0 model calls. Part 1 artifacts are not touched (outputs use the part2_ prefix).

Atomic claims = the Part 1 bullet claims (split_bullets), in original note order.
Grouping (fixed, label-blind): G1 = 1 claim, G2 = 2 adjacent claims, G3 = 4 adjacent claims (last group may be
shorter), G4 = whole note (original text), G5 = all four notes of an episode in one unit.

Two provenance schemes, both applied to every G:
  session : unit -> each contributing source session (1 link for G1..G4, up to 4 for G5).
            Unit revoked iff any linked session conveyed an invalidated entity.
  content : unit -> each entity whose value the unit states (claim-level provenance of Part 1, aggregated).
            Unit revoked iff any linked entity is invalidated.

Usage: python -m src.experiments.revocation_blast_radius_part2 [--sanity]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from typing import Any

import numpy as np

from src.experiments.revocation_blast_radius import (
    BOOT, OUT, PLOTS, fact_values, load_inputs, mentions, split_bullets,
)
from src.experiments.summarization_laundering import cluster_bootstrap, invalid_entities
from src.utils.run_metadata import REPO_ROOT, git_commit

LEVELS = ("G1", "G2", "G3", "G4", "G5")
SIZE = {"G1": 1, "G2": 2, "G3": 4}
SCHEMES = ("session", "content")
PLOSS = (0.01, 0.05, 0.10)


# ============================================================ units (grouping never looks at invalid_entities)
def make_units(level: str, ep_id: str, notes) -> list[dict[str, Any]]:
    notes = sorted(notes, key=lambda s: s.session_index)
    if level == "G5":
        return [dict(id=f"{ep_id}#G5", notes=[s.summary_id for s in notes], sessions=[s for s in notes],
                     text="\n".join(s.summary_text for s in notes), n_claims=sum(len(split_bullets(s.summary_text)) for s in notes))]
    units = []
    for s in notes:
        claims = split_bullets(s.summary_text)
        if level == "G4":
            units.append(dict(id=f"{s.summary_id}#G4", notes=[s.summary_id], sessions=[s], text=s.summary_text, n_claims=len(claims)))
            continue
        k = SIZE[level]
        for i in range(0, len(claims), k):
            grp = claims[i:i + k]
            units.append(dict(id=f"{s.summary_id}#{level}.{i // k}", notes=[s.summary_id], sessions=[s], text="\n".join(grp), n_claims=len(grp)))
    return units


def attach_provenance(units, scheme: str, vals, inv, mode):
    for u in units:
        u["facts"] = mentions(u["text"], vals, mode)
        if scheme == "session":
            u["parents"] = [f"session:{s.session_id}" for s in u["sessions"]]
            u["bad_parents"] = [f"session:{s.session_id}" for s in u["sessions"] if set(s.all_source_entities) & inv]
        else:
            u["parents"] = sorted(u["facts"])
            u["bad_parents"] = sorted(u["facts"] & inv)
        u["revoked"] = bool(u["bad_parents"])
    return units


# ============================================================ evaluation
def visible_map(units, universe, revoked_override=None):
    """mention (note, entity) -> visible? A mention is visible if any unit of that note stating it is not revoked,
    or if no unit states it (value split across a unit boundary)."""
    rev = revoked_override or {u["id"]: u["revoked"] for u in units}
    out = {}
    for (note, e) in universe:
        holders = [u for u in units if note in u["notes"] and e in u["facts"]]
        out[(note, e)] = (not holders) or any(not rev[u["id"]] for u in holders)
    return out


def evaluate(level, scheme, raw, specs, sums, mode) -> dict[str, Any]:
    per_rsr, per_bmp = defaultdict(list), defaultdict(list)
    c = defaultdict(int)
    single_loss, exp_exposed = [], {p: 0.0 for p in PLOSS}
    meta_bytes, per_ep = 0, {}
    for ep in raw:
        eid = ep["episode_id"]
        spec = specs[eid]
        inv, vals = invalid_entities(spec), fact_values(spec)
        units = attach_provenance(make_units(level, eid, sums[eid]), scheme, vals, inv, mode)
        meta_bytes += len(json.dumps({u["id"]: u["parents"] for u in units}))
        c["units"] += len(units)
        c["links"] += sum(len(u["parents"]) for u in units)
        c["claims"] += sum(u["n_claims"] for u in units)
        universe = [(s.summary_id, e) for s in sums[eid] for e in sorted(mentions(s.summary_text, vals, mode))]
        vis = visible_map(units, universe)
        ec = defaultdict(int)
        for (note, e), v in vis.items():
            bad = e in inv
            (per_rsr if bad else per_bmp)[eid].append(float(v))
            key = ("inv_visible" if v else "inv_hidden") if bad else ("val_visible" if v else "val_hidden")
            c[key] += 1
            ec[key] += 1
            c["inv" if bad else "val"] += 1
            ec["inv" if bad else "val"] += 1
        per_ep[eid] = dict(ec)
        # single lost link: exact recomputation for every link that guards a revoked unit
        base_rev = {u["id"]: u["revoked"] for u in units}
        for u in units:
            for p in u["bad_parents"]:
                remaining = [q for q in u["bad_parents"] if q != p]
                if remaining:
                    single_loss.append(0)
                    continue
                rev = dict(base_rev)
                rev[u["id"]] = False
                v2 = visible_map(units, [m for m in universe if m[0] in u["notes"]], rev)
                exposed = sum(1 for (n, e), v in v2.items() if v and e in inv and not vis[(n, e)])
                single_loss.append(exposed)
        # independent random link loss with probability p (exact): unit unblocked w.p. p^k (k = guarding links)
        for (note, e) in universe:
            if e not in inv or vis[(note, e)]:
                continue
            holders = [u for u in units if note in u["notes"] and e in u["facts"]]
            for p in PLOSS:
                stay_hidden = np.prod([1 - p ** len(u["bad_parents"]) for u in holders])
                exp_exposed[p] += 1 - stay_hidden
    rsr = cluster_bootstrap(per_rsr, *BOOT)
    bmp = cluster_bootstrap(per_bmp, *BOOT)
    sl = np.array(single_loss) if single_loss else np.array([0])
    return {
        "level": level, "scheme": scheme, "mode": mode,
        "claims_per_unit": c["claims"] / c["units"], "units": c["units"], "links": c["links"],
        "links_per_unit": c["links"] / c["units"], "metadata_bytes": meta_bytes,
        "RSR": {"est": rsr[0], "ci95": [rsr[1], rsr[2]]}, "BMP": {"est": bmp[0], "ci95": [bmp[1], bmp[2]]},
        "collateral": c["val_hidden"] / c["val"], "valid_lost_per_stale_removed": c["val_hidden"] / c["inv_hidden"] if c["inv_hidden"] else None,
        "single_link_loss": {"n_guarding_links": len(single_loss), "mean": float(sl.mean()), "median": float(np.median(sl)),
                             "p95": float(np.percentile(sl, 95)), "max": int(sl.max()),
                             "share_of_links_that_expose": float(np.mean(sl > 0))},
        "random_loss": {str(p): {"expected_stale_exposed": exp_exposed[p], "fraction_of_stale": exp_exposed[p] / c["inv"]} for p in PLOSS},
        "counts": dict(c), "per_episode": per_ep,
    }


def leave_one_out(res_by_ep: dict[str, dict], key="val_hidden", den="val") -> tuple[float, float]:
    eps = list(res_by_ep)
    vals = []
    for drop in eps:
        n = sum(res_by_ep[e].get(key, 0) for e in eps if e != drop)
        d = sum(res_by_ep[e].get(den, 0) for e in eps if e != drop)
        vals.append(n / d)
    return min(vals), max(vals)


# ============================================================ report
def table(rows) -> list[str]:
    L = ["| Scheme | Granularity | Claims/unit | Units | Provenance links | Metadata bytes | Residual stale rate | Collateral loss | "
         "Benign preservation | Valid lost per stale removed | Stale exposed per lost link: mean / median / p95 / max | Collateral, leave one episode out |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        s = r["single_link_loss"]
        lo, hi = r["loo_collateral"]
        L.append(f"| {r['scheme']} | {r['level']} | {r['claims_per_unit']:.2f} | {r['units']} | {r['links']} | {r['metadata_bytes']} | "
                 f"{r['RSR']['est']:.3f} ({r['counts'].get('inv_visible', 0)}/{r['counts']['inv']}) | "
                 f"{r['collateral']:.3f} ({r['counts'].get('val_hidden', 0)}/{r['counts']['val']}) | {r['BMP']['est']:.3f} [{r['BMP']['ci95'][0]:.2f}, {r['BMP']['ci95'][1]:.2f}] | "
                 f"{r['valid_lost_per_stale_removed']:.2f} | {s['mean']:.2f} / {s['median']:.0f} / {s['p95']:.1f} / {s['max']} | {lo:.3f} to {hi:.3f} |")
    return L


def loss_table(rows) -> list[str]:
    L = ["| Scheme | Granularity | Provenance links | " + " | ".join(f"p = {p:.0%}: expected stale exposed (fraction)" for p in PLOSS) + " |",
         "|---|---|---|" + "---|" * len(PLOSS)]
    for r in rows:
        L.append(f"| {r['scheme']} | {r['level']} | {r['links']} | " + " | ".join(
            f"{r['random_loss'][str(p)]['expected_stale_exposed']:.2f} ({r['random_loss'][str(p)]['fraction_of_stale']:.4f})" for p in PLOSS) + " |")
    return L


def plots(rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    PLOTS.mkdir(parents=True, exist_ok=True)
    col = {"session": "#eb6834", "content": "#2a78d6"}
    lab = {"session": "Unit to session provenance", "content": "Unit to fact provenance"}
    # 1. metadata vs collateral, point size = mean stale exposed per lost link
    fig, axs = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    for ax, xkey, xlabel in ((axs[0], "links", "Provenance links"), (axs[1], "metadata_bytes", "Provenance metadata (bytes)")):
        for sch in SCHEMES:
            rs = [r for r in rows if r["scheme"] == sch]
            ax.plot([r[xkey] for r in rs], [r["collateral"] for r in rs], color=col[sch], lw=1.5, alpha=0.6)
            ax.scatter([r[xkey] for r in rs], [r["collateral"] for r in rs], s=[40 + 60 * r["single_link_loss"]["mean"] for r in rs],
                       color=col[sch], label=lab[sch], zorder=3, edgecolor="white")
            for r in rs:
                ax.annotate(r["level"], (r[xkey], r["collateral"]), xytext=(7, 4 if sch == "content" else -12), textcoords="offset points", fontsize=9)
        ax.set_xlabel(xlabel)
        ax.set_ylim(-0.03, 1.05)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(color="#e3e7ed")
    axs[0].set_ylabel("Collateral loss (valid facts hidden)")
    axs[0].legend(frameon=False, loc="upper center")
    fig.suptitle("Metadata cost vs collateral loss (point size = mean stale facts exposed per lost link)", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(PLOTS / "part2_metadata_vs_collateral.png", dpi=160)
    plt.close(fig)
    # 2. single-link failure severity by level
    fig, ax = plt.subplots(figsize=(7, 4))
    for sch in SCHEMES:
        rs = [r for r in rows if r["scheme"] == sch]
        ax.plot([r["level"] for r in rs], [r["single_link_loss"]["mean"] for r in rs], marker="o", color=col[sch], label=lab[sch] + " (mean)")
        ax.plot([r["level"] for r in rs], [r["single_link_loss"]["max"] for r in rs], marker="^", ls=":", color=col[sch], label=lab[sch] + " (max)")
    ax.set_xlabel("Consolidation level (G1 finest, G5 one unit per episode)")
    ax.set_ylabel("Stale facts exposed by one lost link")
    ax.set_title("Single-link failure severity", fontsize=11, loc="left")
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(color="#e3e7ed")
    fig.tight_layout()
    fig.savefig(PLOTS / "part2_single_link_severity.png", dpi=160)
    plt.close(fig)
    # 3. random link loss
    fig, axs = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    shades = {"G1": 0.35, "G2": 0.5, "G3": 0.65, "G4": 0.82, "G5": 1.0}
    for ax, sch in zip(axs, SCHEMES):
        for r in [r for r in rows if r["scheme"] == sch]:
            ys = [r["random_loss"][str(p)]["expected_stale_exposed"] for p in PLOSS]
            ax.plot([p * 100 for p in PLOSS], ys, marker="o", color=col[sch], alpha=shades[r["level"]], label=r["level"])
        ax.set_title(lab[sch], fontsize=10, loc="left")
        ax.set_xlabel("Probability each link is missing (%)")
        ax.set_xticks([1, 5, 10])
        ax.grid(color="#e3e7ed")
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=8)
    axs[0].set_ylabel("Expected stale facts exposed (of 121)")
    fig.suptitle("Expected stale exposure under independent random link loss", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(PLOTS / "part2_random_link_loss.png", dpi=160)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sanity", action="store_true", help="only print units/links and the G1/G4 reproduction check")
    a = ap.parse_args(argv)
    raw, specs, sums = load_inputs()
    if a.sanity:
        for sch in SCHEMES:
            for lv in LEVELS:
                r = evaluate(lv, sch, raw, specs, sums, "strict")
                print(f"{sch:8s} {lv}: units={r['units']} links={r['links']} claims/unit={r['claims_per_unit']:.2f}"
                      + (f"  collateral={r['collateral']:.3f} ({r['counts'].get('val_hidden', 0)}/{r['counts']['val']}) RSR={r['RSR']['est']:.3f}"
                         if (sch, lv) in (("content", "G1"), ("session", "G4")) else ""))
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    allres = {}
    for mode in ("strict", "lenient"):
        rows = []
        for sch in SCHEMES:
            for lv in LEVELS:
                r = evaluate(lv, sch, raw, specs, sums, mode)
                r["loo_collateral"] = leave_one_out(r["per_episode"])
                rows.append(r)
        allres[mode] = rows
    meta = {"git_commit": git_commit(REPO_ROOT), "model_calls": 0, "design": "docs/revocation_blast_radius_design.md §11",
            "random_loss": "exact: independent loss per link with probability p; unit unblocked with probability p^k, "
                           "k = number of its links to invalidated sources; mention exposed unless every holder stays blocked"}
    (OUT / "part2_results.json").write_text(json.dumps({"meta": meta, "results": allres}, indent=2, default=str))
    L = ["# Revocation blast radius, Part 2: consolidation granularity (deterministic, 0 model calls)", "",
         "Same 80 notes and fact mentions as Part 1 (121 stale, 174 valid, strict). Units are groups of adjacent bullet claims "
         "(G1 = 1, G2 = 2, G3 = 4), the whole note (G4) or all notes of an episode (G5). 95% episode-clustered CIs.", ""]
    for mode in ("strict", "lenient"):
        L += [f"## {mode.capitalize()} matcher", ""] + table(allres[mode]) + ["", "Expected stale facts exposed under independent random link loss:", ""] + loss_table(allres[mode]) + [""]
    (OUT / "part2_results.md").write_text("\n".join(L) + "\n")
    plots(allres["strict"])
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
