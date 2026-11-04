"""Phase 3: export the controlled fact-level store's ground truth for inspection.

Outputs (in outputs.ground_truth_dir):
  ground_truth_graphs.json  per-episode normalized nodes/edges/events/tasks
  graph_consistency.json    where the three dataset edge sources disagree
  redaction_log.json        every deletion-request text we redacted (original preserved)
  store_summary.json        counts + provenance (dataset sha256, MEME commit)

The raw dataset file is only read, never modified.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter

from src.experiments.common import load_lineage_config, load_specs, run_metadata, write_json
from src.meme_adapter.build_store import TASK_FLAGS, consistency_report, export_graph_json
from src.utils.logging_utils import get_logger, log_event
from src.utils.run_metadata import REPO_ROOT


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/meme_lineage.yaml")
    args = ap.parse_args(argv)
    t0 = time.time()
    cfg = load_lineage_config(args.config)
    out = REPO_ROOT / cfg["outputs"]["ground_truth_dir"]
    log = get_logger("phase3", out / "phase3.log.jsonl")
    specs = load_specs(cfg)

    graphs = [export_graph_json(s) for s in specs]
    write_json(out / "ground_truth_graphs.json", graphs)
    write_json(out / "graph_consistency.json", consistency_report(specs))
    redactions = [r for s in specs for r in s.redactions]
    bad = [r for r in redactions if r["deleted_value"].lower() in r["redacted_text"].lower()]
    if bad:
        raise RuntimeError(f"Redaction failed for {len(bad)} records: {bad[:2]}")
    write_json(out / "redaction_log.json", {
        "procedure": ("For each gold_fact with type == 'delete', the rendered text is replaced by "
                      "'[Deletion request] The user asked the assistant to remove their <entity> from "
                      "memory.' The original fact_text is preserved here and in FactRecord.original_text "
                      "(never rendered). No other record is modified. The raw dataset file is untouched."),
        "n_redacted": len(redactions), "records": redactions})

    summary = {
        **run_metadata(cfg, t0, len(specs)),
        "n_records": sum(len(s.records) for s in specs),
        "record_kinds": dict(Counter(r.kind for s in specs for r in s.records)),
        "n_entity_nodes": sum(len(g["nodes"]) for g in graphs),
        "n_gt_edges": sum(len(s.gt_edges) for s in specs),
        "edges_per_episode": dict(sorted(Counter(len(s.gt_edges) for s in specs).items())),
        "n_rules": sum(len(s.rules) for s in specs),
        "tasks": dict(Counter(f"{t.task_type}/hop{t.hop}" for s in specs for t in s.tasks)),
        "task_flags": {f: {"description": d, "count": sum(f in t.flags for s in specs for t in s.tasks)}
                       for f, d in TASK_FLAGS.items()},
        "deleted_entity_has_descendants": sorted(
            s.episode_id for s in specs if s.graph().get_descendants(s.deleted_entity)),
    }
    write_json(out / "store_summary.json", summary)
    log_event(log, "phase3_done", n_episodes=len(specs), n_edges=summary["n_gt_edges"])
    print({k: summary[k] for k in ("n_episodes", "n_records", "n_gt_edges", "edges_per_episode", "tasks")})
    return 0


if __name__ == "__main__":
    sys.exit(main())
