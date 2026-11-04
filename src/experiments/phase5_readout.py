"""Optional Phase 5 LLM read-out: does state-level degradation translate into answer degradation?

PRE-REGISTERED sampling rule: docs/phase5_llm_readout_sampling.md. The manifest of sampled
(episode, edge-mask) stores is generated deterministically from the Phase 5 mask population
WITHOUT any LLM output, and committed before any API call (`--make-manifest`).

Steps:
  --make-manifest  build manifest.json + contexts/<sample_id>.txt (+ pre-event contexts) and record
                   each sampled task's deterministic state-level correctness. No API.
  --dry-run        print planned call counts. No API.
  (default)        answer every sampled store's Cas/Abs/Del questions with MEME's UNIFIED_ANSWER_PROMPT
                   and score with MEME's judge_episode; compare to state-level correctness.

Phase 5 numerical results are only READ (recomputed deterministically), never modified.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import random
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from src.baseline.perfect_lineage import maintain, render_active_store
from src.evaluation.metrics import evaluate
from src.meme_adapter.build_store import EpisodeSpec, build_episode
from src.meme_adapter.load import load_meme
from src.utils.config import load_config
from src.utils.llm import BLOCKED_STATUS, MissingAPIKeyError, openai_client, usage_totals
from src.utils.logging_utils import get_logger, log_event
from src.utils.run_metadata import REPO_ROOT, git_commit

LEVELS = ("L100", "L75", "L50", "L25", "L0")


def level_of(c: float) -> str | None:
    if c == 1.0:
        return "L100"
    if 0.75 <= c < 1.0:
        return "L75"
    if 0.5 <= c < 0.75:
        return "L50"
    if 0.25 <= c < 0.5:
        return "L25"
    if c == 0.0:
        return "L0"
    return None  # (0, 0.25) is not sampled (pre-registered)


def removal_type(spec: EpisodeSpec, missing: tuple[tuple[str, str], ...]) -> str | None:
    if not missing or len(missing) == len(spec.relevant_edges()):
        return None
    g = spec.graph()
    return "intermediate" if any(g.get_children(c) for _, c in missing) else "leaf"


def population(specs: list[EpisodeSpec]) -> list[dict[str, Any]]:
    rows = []
    for s in specs:
        edges = s.relevant_edges()
        for k in range(len(edges) + 1):
            for m in itertools.combinations(edges, k):
                c = (len(edges) - k) / len(edges)
                lv = level_of(c)
                if lv is None:
                    continue
                rows.append({"episode_id": s.episode_id, "domain": s.domain, "level": lv,
                             "removal_type": removal_type(s, m), "completeness": c, "n_missing": k,
                             "missing_edges": [f"{p}->{q}" for p, q in m]})
    return rows


def sample(pop: list[dict[str, Any]], per_cell: int, seed: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Pre-registered: per cell (domain x level x removal_type), shuffle the sorted list of eligible
    episodes with Random(seed), take the first `per_cell`, and for each pick ONE mask uniformly
    (rng.choice over that episode's eligible masks, sorted). Cells processed in sorted order."""
    rng = random.Random(seed)
    cells: dict[tuple[str, str, str], dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for r in pop:
        cells[(r["domain"], r["level"], r["removal_type"] or "-")][r["episode_id"]].append(r)
    out, shortfall = [], {}
    for cell in sorted(cells):
        eps = sorted(cells[cell])
        rng.shuffle(eps)
        chosen = eps[:per_cell]
        if len(chosen) < per_cell:
            shortfall["/".join(cell)] = len(chosen)
        for e in chosen:
            masks = sorted(cells[cell][e], key=lambda r: "|".join(r["missing_edges"]))
            m = rng.choice(masks)
            out.append({"sample_id": f"{cell[0][:2]}-{cell[1]}-{cell[2]}-{e}", **m})
    return out, shortfall


def build_manifest(cfg: dict[str, Any], out: Path) -> dict[str, Any]:
    raw = load_meme(cfg["dataset"]["path"], cfg["dataset"]["sha256"])
    specs = {e["episode_id"]: build_episode(e) for e in raw}
    pop = population(list(specs.values()))
    samples, shortfall = sample(pop, cfg["sampling"]["per_cell"], cfg["sampling"]["seed"])
    cdir = out / "contexts"
    cdir.mkdir(parents=True, exist_ok=True)
    exclude = set(cfg["primary_exclude_flags"])
    for smp in samples:
        spec = specs[smp["episode_id"]]
        missing = {tuple(x.split("->")) for x in smp["missing_edges"]}
        recorded = [e for e in spec.gt_edges if e not in missing]
        res = maintain(spec, recorded)
        oracle = maintain(spec, spec.gt_edges.keys())
        ctx = "\n".join(render_active_store(spec, res))
        (cdir / f"{smp['sample_id']}.txt").write_text(ctx)
        m = evaluate(spec, res, oracle)
        smp["context_sha256"] = hashlib.sha256(ctx.encode()).hexdigest()
        smp["state_level"] = [{"task_type": t["task_type"], "target": t["target"], "hop": t["hop"],
                               "flags": t["flags"], "clean": not (set(t["flags"]) & exclude),
                               "state_correct": t["correct"]} for t in m["tasks"]]
    for eid in sorted({s["episode_id"] for s in samples}):
        spec = specs[eid]
        by_id = {r.record_id: r for r in spec.records}
        ids = [i for e in sorted(spec.pre_support) for i in spec.pre_support[e]] + \
              [r.record_id for r in spec.records if r.kind == "rule"]
        (cdir / f"pre_{eid}.txt").write_text("\n".join(dict.fromkeys(by_id[i].text for i in ids)))
    cells = defaultdict(int)
    for s in samples:
        cells[f"{s['domain']}/{s['level']}/{s['removal_type'] or '-'}"] += 1
    manifest = {"rule": "docs/phase5_llm_readout_sampling.md", "seed": cfg["sampling"]["seed"],
                "per_cell": cfg["sampling"]["per_cell"], "population_size": len(pop),
                "n_samples": len(samples), "n_episodes": len({s["episode_id"] for s in samples}),
                "cells": dict(sorted(cells.items())), "shortfall": shortfall,
                "task_type_counts": dict(sorted(_count_tasks(samples).items())),
                "dataset_sha256": cfg["dataset"]["sha256"], "meme_commit": git_commit(REPO_ROOT / "external/meme"),
                "samples": samples}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def _count_tasks(samples: list[dict[str, Any]]) -> dict[str, int]:
    c: dict[str, int] = defaultdict(int)
    for s in samples:
        for t in s["state_level"]:
            c[t["task_type"]] += 1
    return c


def planned_calls(manifest: dict[str, Any]) -> dict[str, Any]:
    after = sum(len(s["state_level"]) for s in manifest["samples"])
    before = sum(len(s["state_level"]) for s in {s["episode_id"]: s for s in manifest["samples"]}.values())
    return {"answer": after + before, "judge_upper_bound": after + before * 1,
            "note": "before-questions are answered once per episode (identical pre-event store); "
                    "identical judge prompts are cached"}


def run(cfg: dict[str, Any], out: Path, client: Any, log: Any) -> dict[str, Any]:
    from src.experiments.summarization_laundering import answer, import_meme
    manifest = json.loads((out / "manifest.json").read_text())
    prompt_tmpl, LLMJudge, judge_episode = import_meme(REPO_ROOT / cfg["meme_code"])
    judge = LLMJudge(client=client.with_role("judge"), model=cfg["judge"]["model"])
    raw = {e["episode_id"]: e for e in load_meme(cfg["dataset"]["path"], cfg["dataset"]["sha256"])}
    acfg = {"answer": cfg["answer"]}
    rows = []
    for smp in manifest["samples"]:
        ep = raw[smp["episode_id"]]
        ctx = (out / "contexts" / f"{smp['sample_id']}.txt").read_text()
        if hashlib.sha256(ctx.encode()).hexdigest() != smp["context_sha256"]:
            raise RuntimeError(f"context for {smp['sample_id']} changed after pre-registration")
        pre = (out / "contexts" / f"pre_{smp['episode_id']}.txt").read_text()
        bq = {(q["task_type"], q["entity"][0]): q for q in ep["before_questions"]["questions"]}
        aq = {(q["task_type"], q["entity"][0]): q for q in ep["after_questions"]["questions"]}
        keys = [(t["task_type"], t["target"]) for t in smp["state_level"]]
        ac = client.with_role("answer")
        before = [{**bq[k], "agent_answer": answer(ac, prompt_tmpl, acfg, pre, bq[k]["question"])} for k in keys if k in bq]
        after = [{**aq[k], "agent_answer": answer(ac, prompt_tmpl, acfg, ctx, aq[k]["question"])} for k in keys]
        j = judge_episode({"episode_id": smp["episode_id"], "before_answers": before, "after_answers": after}, judge, 4)
        for t, a in zip(smp["state_level"], j["after_answers"]):
            rows.append({"sample_id": smp["sample_id"], "episode_id": smp["episode_id"], "domain": smp["domain"],
                         "level": smp["level"], "removal_type": smp["removal_type"], **t,
                         "answer": a["agent_answer"], "llm_real_pass": a.get("pass_type") == "real",
                         "llm_u_pass": bool(a.get("u_pass")), "judge_reason": a.get("u_reason")})
        log_event(log, "sample_done", sample_id=smp["sample_id"])
    with open(out / "readout_rows.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return summarize(rows)


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for lv in LEVELS:
        for tt in ("Cas", "Abs", "Del"):
            rs = [r for r in rows if r["clean"] and r["level"] == lv and r["task_type"] == tt]
            if not rs:
                continue
            n = len(rs)
            out[f"{lv}/{tt}"] = {
                "n": n, "state_accuracy": sum(r["state_correct"] for r in rs) / n,
                "llm_accuracy": sum(r["llm_real_pass"] for r in rs) / n,
                "agreement": sum(r["state_correct"] == r["llm_real_pass"] for r in rs) / n,
                "llm_recovers_despite_stale_state": sum((not r["state_correct"]) and r["llm_real_pass"] for r in rs),
                "llm_fails_despite_correct_state": sum(r["state_correct"] and not r["llm_real_pass"] for r in rs)}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/phase5_readout.yaml")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--make-manifest", action="store_true")
    g.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    cfg = load_config(REPO_ROOT / args.config, required=["dataset.path", "dataset.sha256", "sampling.per_cell",
                                                         "sampling.seed", "answer.model", "judge.model", "meme_code",
                                                         "primary_exclude_flags", "output_dir"])
    out = REPO_ROOT / cfg["output_dir"]
    out.mkdir(parents=True, exist_ok=True)
    log = get_logger("phase5_readout", out / "readout.log.jsonl")
    if args.make_manifest:
        if (out / "manifest.json").exists():
            print("ERROR: manifest.json already exists (pre-registered); refusing to overwrite.", file=sys.stderr)
            return 2
        m = build_manifest(cfg, out)
        (out / "plan.json").write_text(json.dumps({"planned_calls": planned_calls(m)}, indent=2))
        print(json.dumps({k: m[k] for k in ("n_samples", "n_episodes", "cells", "shortfall", "task_type_counts")}, indent=2))
        return 0
    manifest = json.loads((out / "manifest.json").read_text())
    p = planned_calls(manifest)
    (out / "plan.json").write_text(json.dumps({"planned_calls": p}, indent=2))
    if args.dry_run:
        print(json.dumps(p, indent=2))
        return 0
    try:
        client = openai_client(out / "llm_cache.jsonl", out / "llm_failures.jsonl")
    except MissingAPIKeyError as e:
        (out / "run_status.json").write_text(json.dumps({"status": BLOCKED_STATUS, "error": str(e), "planned_calls": p}, indent=2))
        print(BLOCKED_STATUS, file=sys.stderr)
        return 3
    t0 = time.time()
    try:
        res = run(cfg, out, client, log)
    except Exception as e:
        (out / "run_status.json").write_text(json.dumps({"status": "FAILED", "error": f"{type(e).__name__}: {e}",
                                                         "usage": usage_totals(client.usage)}, indent=2))
        print(f"FAILED: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    (out / "summary.json").write_text(json.dumps({"status": "COMPLETED", "runtime_sec": round(time.time() - t0, 2),
                                                  "results": res, "usage": usage_totals(client.usage)}, indent=2))
    (out / "run_status.json").write_text(json.dumps({"status": "COMPLETED"}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
