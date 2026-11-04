"""Phase 4: oracle complete-lineage condition of the AMU-inspired fact-level lineage-gating adaptation.

Conditions (all deterministic):
  complete            all ground-truth dependency edges recorded            (oracle)
  no_lineage          no edges recorded; events change only their source    (lower reference)
each under both maintenance variants (recorded_only, rule_text_as_lineage).

Outputs (outputs.complete_lineage_dir): complete_lineage_summary.json,
complete_lineage_per_episode.jsonl, complete_lineage.md
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import defaultdict
from typing import Any

from src.experiments.common import (
    evaluate_mask, load_lineage_config, load_specs, mean, run_metadata, task_ok, write_json, write_jsonl,
)
from src.utils.logging_utils import get_logger, log_event
from src.utils.run_metadata import REPO_ROOT


def summarize(rows: list[dict[str, Any]], exclude: set[str]) -> dict[str, Any]:
    acc: dict[str, dict[str, list[int]]] = defaultdict(lambda: {"clean": [], "all": []})
    for r in rows:
        for t in r["tasks"]:
            key = t["task_type"] + (f"_hop{t['hop']}" if t["hop"] else "")
            for k in {t["task_type"], key}:
                acc[k]["all"].append(int(t["correct"]))
                if task_ok(t, exclude):
                    acc[k]["clean"].append(int(t["correct"]))
    acc_out = {k: {"accuracy_clean": mean(v["clean"]), "n_clean": len(v["clean"]),
                   "accuracy_all_tasks": mean(v["all"]), "n_all": len(v["all"])}
               for k, v in sorted(acc.items())}
    return {
        "task_accuracy": acc_out,
        "descendant_nodes_updated_or_blocked": sum(r["n_affected"] - len(r["false_affected"]) for r in rows),
        "true_descendant_nodes": sum(r["n_true_descendants"] for r in rows),
        "false_blocks": sum(len(r["false_affected"]) for r in rows),
        "missed_dependents": sum(len(r["missed_descendants"]) for r in rows),
        "stale_dependents_remaining": sum(len(r["stale_entities"]) for r in rows),
        "recall_mean": mean([r["recall"] for r in rows]),
        "precision_mean": mean([r["precision"] for r in rows]),
        "residual_stale_rate_mean": mean([r["residual_stale_rate"] for r in rows]),
        "dependent_state_accuracy_mean": mean([r["dependent_state_accuracy"] for r in rows]),
        "benign_preservation_mean": mean([r["benign_preservation"] for r in rows]),
        "benign_invalidated_total": sum(len(r["benign_invalidated"]) for r in rows),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/meme_lineage.yaml")
    args = ap.parse_args(argv)
    t0 = time.time()
    cfg = load_lineage_config(args.config)
    out = REPO_ROOT / cfg["outputs"]["complete_lineage_dir"]
    log = get_logger("phase4", out / "phase4.log.jsonl")
    specs = load_specs(cfg)
    exclude = set(cfg["primary_exclude_flags"])

    per_ep: list[dict[str, Any]] = []
    results: dict[str, Any] = {}
    cache: dict[str, Any] = {}
    for vname, v in cfg["variants"].items():
        for cond in ("complete", "no_lineage"):
            rows = []
            for s in specs:
                removed = [] if cond == "complete" else list(s.gt_edges)
                r = evaluate_mask(s, removed, v["rule_triggers"], cache)
                r.update({"variant": vname, "condition": cond})
                rows.append(r)
            per_ep.extend(rows)
            results[f"{vname}/{cond}"] = summarize(rows, exclude)
            log_event(log, "condition_done", variant=vname, condition=cond,
                      cas=results[f"{vname}/{cond}"]["task_accuracy"].get("Cas", {}).get("accuracy_clean"))

    # Every task that is NOT clean must fail only because of its flag; list oracle failures explicitly.
    oracle_failures = [
        {"episode_id": r["episode_id"], **t} for r in per_ep
        if r["variant"] == cfg["primary_variant"] and r["condition"] == "complete"
        for t in r["tasks"] if not t["correct"]]

    summary = {**run_metadata(cfg, t0, len(specs)), "primary_exclude_flags": sorted(exclude),
               "conditions": results, "oracle_failures_primary_variant": oracle_failures}
    write_json(out / "complete_lineage_summary.json", summary)
    write_jsonl(out / "complete_lineage_per_episode.jsonl", per_ep)

    lines = ["# Phase 4 — complete-lineage oracle (AMU-inspired fact-level lineage-gating adaptation)", "",
             f"{len(specs)} MEME nofiller episodes. Accuracy on clean tasks (flags excluded: "
             f"{', '.join(sorted(exclude))}); all-task accuracy in parentheses.", "",
             "| Variant / condition | Cas | Abs | Del | recall | precision | residual stale | benign pres. | false blocks | missed |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for k, r in results.items():
        a = r["task_accuracy"]
        f = lambda t: (f"{a[t]['accuracy_clean']:.3f} ({a[t]['accuracy_all_tasks']:.3f})" if t in a else "-")
        lines.append(f"| {k} | {f('Cas')} | {f('Abs')} | {f('Del')} | {r['recall_mean']:.3f} | "
                     f"{'-' if r['precision_mean'] is None else format(r['precision_mean'], '.3f')} | "
                     f"{r['residual_stale_rate_mean']:.3f} | {r['benign_preservation_mean']:.3f} | "
                     f"{r['false_blocks']} | {r['missed_dependents']} |")
    lines += ["", f"Oracle (complete, {cfg['primary_variant']}) task failures: {len(oracle_failures)} "
              f"(all flagged: {all(t['flags'] for t in oracle_failures)})"]
    (out / "complete_lineage.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    unexplained = [t for t in oracle_failures if not t["flags"]]
    if unexplained:
        print(f"ERROR: {len(unexplained)} oracle failures without a dataset flag", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
