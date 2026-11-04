"""Phase 5 (OUR NEW EXPERIMENT): incomplete semantic lineage in the controlled fact-level store.

For every episode: take the complete ground-truth dependency graph, enumerate EVERY subset
of removed edges (|E| <= enumeration.max_exhaustive_edges; stratified sampling otherwise),
apply MEME's update/deletion events, maintain state using only the remaining recorded
lineage, and score deterministically against MEME ground truth.

Lineage completeness here = retained ground-truth semantic fact-dependency edges / all such
edges in the episode. This is a DIFFERENT definition from the published AMU degradation
experiment (fraction of columns recorded per derivation step); numbers are not comparable.

Aggregation: rows are grouped by realized completeness bin and by number of missing edges.
Task accuracy weights every (episode, task) equally within a group; structural metrics
weight every episode equally. 95% CIs: percentile bootstrap over episodes.

Usage: python -m src.experiments.lineage_ablation --config configs/meme_lineage.yaml
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Callable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from src.experiments.common import (  # noqa: E402
    bootstrap_ci, edge_masks, evaluate_mask, load_lineage_config, load_specs, mean, run_metadata,
    task_ok, write_json,
)
from src.meme_adapter.build_store import EpisodeSpec, edge_type  # noqa: E402
from src.utils.logging_utils import get_logger, log_event  # noqa: E402
from src.utils.run_metadata import REPO_ROOT  # noqa: E402

TASKS = ("Cas", "Abs", "Del")
STRUCT = ("recall", "precision", "residual_stale_rate", "dependent_state_accuracy", "benign_preservation")


def bin_label(c: float, bins: list[list[Any]]) -> str:
    for lo, hi, label in bins:
        if lo == hi and abs(c - lo) < 1e-12:
            return label
    for lo, hi, label in bins:
        if lo != hi and lo <= c < hi and not (lo == 0.0 and c == 0.0):
            return label
    raise ValueError(f"completeness {c} not covered by bins")


def edge_label(spec: EpisodeSpec, e: tuple[str, str]) -> str:
    t = edge_type(spec, e)
    role = "intermediate" if t["child_is_intermediate"] else (t["child_role"] if t["child_role"] != "untested" else "untested leaf")
    rule = "rule" if t["has_replacement_rule"] else "no rule"
    return f"hop{t['hop']} -> {role} ({rule})"


def run_variant(specs: list[EpisodeSpec], cfg: dict[str, Any], rule_triggers: bool,
                log) -> tuple[list[dict[str, Any]], dict[str, str]]:
    en = cfg["enumeration"]
    rng = random.Random(en["seed"])
    rows: list[dict[str, Any]] = []
    modes: dict[str, str] = {}
    cache: dict[str, Any] = {}
    for s in specs:
        mode, masks = edge_masks(s.relevant_edges(), en["max_exhaustive_edges"], en["stratified_per_k"], rng)
        modes[s.episode_id] = mode
        for m in masks:
            rows.append(evaluate_mask(s, m, rule_triggers, cache))
    log_event(log, "variant_done", rule_triggers=rule_triggers, n_rows=len(rows),
              modes={k: sum(v == k for v in modes.values()) for k in set(modes.values())})
    return rows, modes


def aggregate(rows: list[dict[str, Any]], key: Callable[[dict[str, Any]], Any], exclude: set[str],
              boot: dict[str, Any], clean: bool = True) -> list[dict[str, Any]]:
    groups: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    out = []
    for g, grows in groups.items():
        rec: dict[str, Any] = {"group": g, "n_masks": len(grows),
                               "n_episodes": len({r["episode_id"] for r in grows}),
                               "mean_realized_completeness": mean([r["completeness"] for r in grows])}
        for T in TASKS:
            per_ep_task: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
            for r in grows:
                for i, t in enumerate(r["tasks"]):
                    if t["task_type"] == T and (not clean or task_ok(t, exclude)):
                        per_ep_task[r["episode_id"]][f"{i}"].append(int(t["correct"]))
            units = {ep: [sum(v) / len(v) for v in d.values()] for ep, d in per_ep_task.items()}
            pooled = [x for v in units.values() for x in v]
            rec[f"{T}_acc"] = mean(pooled)
            rec[f"{T}_n_tasks"] = len(pooled)
            rec[f"{T}_ci_lo"], rec[f"{T}_ci_hi"] = bootstrap_ci(
                units, lambda xs: sum(xs) / len(xs), boot["n"], boot["seed"], boot["ci"])
        for M in STRUCT:
            per_ep: dict[str, list[float]] = defaultdict(list)
            for r in grows:
                if r[M] is not None:
                    per_ep[r["episode_id"]].append(r[M])
            units = {ep: [sum(v) / len(v)] for ep, v in per_ep.items()}
            rec[M] = mean([u[0] for u in units.values()])
            rec[f"{M}_ci_lo"], rec[f"{M}_ci_hi"] = bootstrap_ci(
                units, lambda xs: sum(xs) / len(xs), boot["n"], boot["seed"], boot["ci"])
        rec["stale_dependents_per_mask"] = mean([len(r["stale_entities"]) for r in grows])
        rec["benign_invalidated_total"] = sum(len(r["benign_invalidated"]) for r in grows)
        out.append(rec)
    return out


def edge_importance(specs: list[EpisodeSpec], rows: list[dict[str, Any]], exclude: set[str],
                    boot: dict[str, Any]) -> list[dict[str, Any]]:
    by_ep: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in rows:
        by_ep[r["episode_id"]].append(r)
    units: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for s in specs:
        erows = by_ep[s.episode_id]
        full = next(r for r in erows if not r["missing_edges"])
        for e in s.relevant_edges():
            name = f"{e[0]}->{e[1]}"
            single = next(r for r in erows if r["missing_edges"] == [name])
            u: dict[str, Any] = {"episode_id": s.episode_id, "edge": name, "label": edge_label(s, e)}
            broken = []
            for i, t in enumerate(single["tasks"]):
                if task_ok(t, exclude) and full["tasks"][i]["correct"] and not t["correct"]:
                    broken.append(f"{t['task_type']}:{t['target']}")
            u["single_removal_broken_tasks"] = broken
            for T in TASKS:
                with_e = [int(t["correct"]) for r in erows if name not in r["missing_edges"]
                          for t in r["tasks"] if t["task_type"] == T and task_ok(t, exclude)]
                without = [int(t["correct"]) for r in erows if name in r["missing_edges"]
                           for t in r["tasks"] if t["task_type"] == T and task_ok(t, exclude)]
                u[f"marginal_drop_{T}"] = (mean(with_e) - mean(without)) if with_e and without else None
            u["single_removal_stale"] = len(single["stale_entities"])
            u["single_removal_recall"] = single["recall"]
            units[u["label"]].append(u)
    out = []
    for label, us in sorted(units.items()):
        rec: dict[str, Any] = {"edge_type": label, "n_edges": len(us),
                               "n_episodes": len({u["episode_id"] for u in us}),
                               "frac_single_removal_breaks_a_task":
                                   mean([1.0 if u["single_removal_broken_tasks"] else 0.0 for u in us]),
                               "mean_tasks_broken_single_removal":
                                   mean([len(u["single_removal_broken_tasks"]) for u in us]),
                               "mean_stale_dependents_single_removal": mean([u["single_removal_stale"] for u in us]),
                               "mean_recall_single_removal": mean([u["single_removal_recall"] for u in us])}
        for T in TASKS:
            vals = {u["episode_id"] + u["edge"]: [u[f"marginal_drop_{T}"]] for u in us
                    if u[f"marginal_drop_{T}"] is not None}
            rec[f"marginal_drop_{T}"] = mean([v[0] for v in vals.values()])
            rec[f"marginal_drop_{T}_ci_lo"], rec[f"marginal_drop_{T}_ci_hi"] = bootstrap_ci(
                vals, lambda xs: sum(xs) / len(xs), boot["n"], boot["seed"], boot["ci"])
        rec["example_broken_tasks"] = sorted({b for u in us for b in u["single_removal_broken_tasks"]})[:6]
        out.append(rec)
    return out


def fmt(x: Any, d: int = 3) -> str:
    return "–" if x is None else (f"{x:.{d}f}" if isinstance(x, float) else str(x))


def write_table(path_base: Path, recs: list[dict[str, Any]], cols: list[tuple[str, str]], title: str,
                notes: list[str]) -> None:
    with open(path_base.with_suffix(".csv"), "w", newline="") as f:
        allkeys = list(recs[0].keys()) if recs else []
        w = csv.DictWriter(f, fieldnames=allkeys)
        w.writeheader()
        for r in recs:
            w.writerow({k: (json.dumps(v) if isinstance(v, list) else v) for k, v in r.items()})
    lines = [f"# {title}", "", *notes, "", "| " + " | ".join(h for h, _ in cols) + " |",
             "|" + "---|" * len(cols)]
    for r in recs:
        cells = []
        for _, k in cols:
            v = r.get(k)
            if k.endswith("_acc") or k in STRUCT:
                lo, hi = r.get(k.replace("_acc", "") + "_ci_lo" if k.endswith("_acc") else f"{k}_ci_lo"), \
                    r.get(k.replace("_acc", "") + "_ci_hi" if k.endswith("_acc") else f"{k}_ci_hi")
                cells.append(fmt(v) + (f" [{lo:.2f}, {hi:.2f}]" if lo is not None and v is not None else ""))
            elif k == "mean_realized_completeness":
                cells.append(f"{100 * v:.1f}%")
            else:
                cells.append(fmt(v))
        lines.append("| " + " | ".join(cells) + " |")
    path_base.with_suffix(".md").write_text("\n".join(lines) + "\n")


def plot_metric(series: dict[str, list[dict[str, Any]]], metric: str, ylabel: str, out: Path,
                diagonal: bool = False) -> None:
    fig, ax = plt.subplots(figsize=(6, 4.2))
    for name, recs in series.items():
        recs = sorted(recs, key=lambda r: r["mean_realized_completeness"])
        x = [100 * r["mean_realized_completeness"] for r in recs]
        y = [r[metric] for r in recs]
        lo = [r[metric] - r[f"{metric}_ci_lo"] if r[f"{metric}_ci_lo"] is not None else 0 for r in recs]
        hi = [r[f"{metric}_ci_hi"] - r[metric] if r[f"{metric}_ci_hi"] is not None else 0 for r in recs]
        ax.errorbar(x, y, yerr=[lo, hi], marker="o", capsize=3, label=name)
    if diagonal:
        ax.plot([0, 100], [0, 1], linestyle=":", color="gray", label="y = completeness")
    ax.set_xlabel("Lineage completeness (%, realized; bin means)")
    ax.set_ylabel(ylabel)
    ax.set_ylim(-0.03, 1.03)
    ax.set_xlim(-3, 103)
    ax.legend(fontsize=8)
    ax.set_title("MEME nofiller, 100 episodes, all edge-removal subsets\n(error bars: 95% bootstrap CI over episodes)", fontsize=9)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out.with_suffix(f".{ext}"), dpi=200)
    plt.close(fig)


def plot_tasks(recs: list[dict[str, Any]], out: Path) -> None:
    fig, ax = plt.subplots(figsize=(6, 4.2))
    recs = sorted(recs, key=lambda r: r["mean_realized_completeness"])
    x = [100 * r["mean_realized_completeness"] for r in recs]
    for T, name in (("Cas", "Cascade"), ("Abs", "Absence"), ("Del", "Deletion (control)")):
        y = [r[f"{T}_acc"] for r in recs]
        lo = [r[f"{T}_acc"] - r[f"{T}_ci_lo"] for r in recs]
        hi = [r[f"{T}_ci_hi"] - r[f"{T}_acc"] for r in recs]
        ax.errorbar(x, y, yerr=[lo, hi], marker="o", capsize=3, label=name)
    ax.set_xlabel("Lineage completeness (%, realized; bin means)")
    ax.set_ylabel("Task accuracy (state-level, clean tasks)")
    ax.set_ylim(-0.03, 1.03)
    ax.set_xlim(-3, 103)
    ax.legend(fontsize=8)
    ax.set_title("Recorded-lineage-only maintenance (primary variant)", fontsize=9)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out.with_suffix(f".{ext}"), dpi=200)
    plt.close(fig)


def plot_edge_types(recs: list[dict[str, Any]], out: Path) -> None:
    recs = sorted(recs, key=lambda r: -(r["mean_tasks_broken_single_removal"] or 0))
    fig, ax = plt.subplots(figsize=(7, 0.45 * len(recs) + 1.5))
    labels = [f"{r['edge_type']}  (n={r['n_edges']})" for r in recs]
    ax.barh(labels, [r["mean_tasks_broken_single_removal"] for r in recs])
    ax.invert_yaxis()
    ax.set_xlabel("Mean # clean Cas/Abs/Del tasks broken when ONLY this edge is missing")
    ax.set_title("Which missing dependency edges matter (primary variant)", fontsize=9)
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(out.with_suffix(f".{ext}"), dpi=200)
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/meme_lineage.yaml")
    args = ap.parse_args(argv)
    t0 = time.time()
    cfg = load_lineage_config(args.config)
    out = REPO_ROOT / cfg["outputs"]["ablation_dir"]
    plots = REPO_ROOT / cfg["outputs"]["plots_dir"]
    out.mkdir(parents=True, exist_ok=True)
    plots.mkdir(parents=True, exist_ok=True)
    log = get_logger("phase5", out / "phase5.log.jsonl")
    specs = load_specs(cfg)
    exclude = set(cfg["primary_exclude_flags"])
    boot = cfg["bootstrap"]
    bins = cfg["completeness_bins"]
    order = [b[2] for b in bins]

    by_bin: dict[str, list[dict[str, Any]]] = {}
    by_k: dict[str, list[dict[str, Any]]] = {}
    by_bin_all_tasks: dict[str, list[dict[str, Any]]] = {}
    importance: dict[str, list[dict[str, Any]]] = {}
    enumeration: dict[str, Any] = {}
    for vname, v in cfg["variants"].items():
        rows, modes = run_variant(specs, cfg, v["rule_triggers"], log)
        with gzip.open(out / f"mask_results_{vname}.jsonl.gz", "wt") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        enumeration[vname] = {"n_masks": len(rows), "modes": dict(sorted(
            {m: sum(x == m for x in modes.values()) for m in set(modes.values())}.items()))}
        recs = aggregate(rows, lambda r: bin_label(r["completeness"], bins), exclude, boot)
        by_bin[vname] = sorted(recs, key=lambda r: order.index(r["group"]))
        by_bin_all_tasks[vname] = sorted(aggregate(rows, lambda r: bin_label(r["completeness"], bins),
                                                   exclude, boot, clean=False),
                                         key=lambda r: order.index(r["group"]))
        by_k[vname] = sorted(aggregate(rows, lambda r: r["n_missing"], exclude, boot), key=lambda r: r["group"])
        importance[vname] = edge_importance(specs, rows, exclude, boot)

    prim = cfg["primary_variant"]
    cols = [("Lineage completeness", "group"), ("mean realized", "mean_realized_completeness"),
            ("masks", "n_masks"), ("episodes", "n_episodes"),
            ("Deletion acc (control)", "Del_acc"), ("Cascade acc", "Cas_acc"), ("Absence acc", "Abs_acc"),
            ("Revocation/update recall", "recall"), ("Revocation precision", "precision"),
            ("Residual stale-state rate", "residual_stale_rate"), ("Benign preservation", "benign_preservation")]
    notes = [
        "AMU-inspired fact-level lineage-gating adaptation (OUR MEME ADAPTATION / OUR NEW EXPERIMENT). "
        "Not a system implemented or evaluated by the AMU authors.",
        "Lineage completeness = retained ground-truth semantic fact-dependency edges / all such edges in the "
        "episode (realized per edge mask). This differs from the published AMU experiment, which degrades the "
        "fraction of columns recorded per derivation step.",
        f"MEME nofiller, {len(specs)} episodes; every edge-removal subset enumerated (no random seeds). "
        f"Accuracy is deterministic state-level scoring vs. MEME gold on clean tasks (excluded flags: "
        f"{', '.join(sorted(exclude))}). [brackets] = 95% bootstrap CI over episodes.",
    ]
    write_table(out / "results", by_bin[prim], cols,
                f"Phase 5 — incomplete semantic lineage, variant `{prim}` (by realized completeness)", notes)
    write_table(out / "results_by_missing_edges", by_k[prim], [("# missing edges", "group")] + cols[1:],
                f"Phase 5 — variant `{prim}` (by number of missing edges)", notes)
    for vname in cfg["variants"]:
        if vname != prim:
            write_table(out / f"results_{vname}", by_bin[vname], cols,
                        f"Phase 5 — secondary variant `{vname}` (rule text also triggers recomputation)", notes)
        write_table(out / f"results_all_tasks_{vname}", by_bin_all_tasks[vname], cols,
                    f"Phase 5 — variant `{vname}`, ALL tasks incl. flagged dataset quirks", notes)
        write_table(out / f"edge_type_importance_{vname}", importance[vname],
                    [("Edge type", "edge_type"), ("# edges", "n_edges"), ("episodes", "n_episodes"),
                     ("P(single removal breaks ≥1 task)", "frac_single_removal_breaks_a_task"),
                     ("mean tasks broken (single removal)", "mean_tasks_broken_single_removal"),
                     ("mean stale dependents (single)", "mean_stale_dependents_single_removal"),
                     ("marginal Δ Cas", "marginal_drop_Cas"), ("marginal Δ Abs", "marginal_drop_Abs"),
                     ("marginal Δ Del", "marginal_drop_Del"), ("examples", "example_broken_tasks")],
                    f"Phase 5 — edge-type importance, variant `{vname}`",
                    notes + ["Single-removal columns: only this one edge is missing; 'tasks broken' counts clean "
                             "tasks that are correct with complete lineage and wrong without this edge.",
                             "marginal Δ = within-episode mean accuracy over ALL masks with the edge present minus "
                             "with it missing, pooled over ALL clean tasks of that type in the episode (so it is "
                             "diluted by tasks that are not downstream of the edge); averaged over edges of the type."])

    names = {"recorded_only": "recorded lineage only (primary)",
             "rule_text_as_lineage": "rule text also triggers (secondary)"}
    plot_metric({names.get(k, k): v for k, v in by_bin.items()}, "recall", "Revocation / update recall",
                plots / "recall_vs_completeness", diagonal=True)
    plot_metric({names.get(k, k): v for k, v in by_bin.items()}, "residual_stale_rate",
                "Residual stale-state rate", plots / "residual_stale_vs_completeness")
    plot_tasks(by_bin[prim], plots / "task_accuracy_vs_completeness")
    plot_edge_types(importance[prim], plots / "edge_type_importance")

    write_json(out / "summary.json", {
        **run_metadata(cfg, t0, len(specs)), "primary_variant": prim,
        "primary_exclude_flags": sorted(exclude), "enumeration": enumeration,
        "by_completeness_bin": by_bin, "by_missing_edges": by_k,
        "by_completeness_bin_all_tasks": by_bin_all_tasks, "edge_type_importance": importance,
        "plots": sorted(str(p.relative_to(REPO_ROOT)) for p in plots.glob("*")),
    })
    print((out / "results.md").read_text())
    print((out / f"edge_type_importance_{prim}.md").read_text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
