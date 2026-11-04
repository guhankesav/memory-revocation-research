"""Shared plumbing for the deterministic MEME lineage experiments (Phases 3-5)."""

from __future__ import annotations

import itertools
import json
import random
import time
from pathlib import Path
from typing import Any, Callable, Iterable, Sequence

import numpy as np

from src.baseline.perfect_lineage import maintain
from src.evaluation.metrics import evaluate
from src.meme_adapter.build_store import EpisodeSpec, build_episode
from src.meme_adapter.load import load_meme, select_episodes
from src.utils.config import load_config
from src.utils.run_metadata import REPO_ROOT, environment_info, git_commit, sha256_file

REQUIRED_KEYS = ["dataset.path", "dataset.sha256", "episodes", "primary_exclude_flags", "variants",
                 "primary_variant", "enumeration.max_exhaustive_edges", "enumeration.stratified_per_k",
                 "enumeration.seed", "bootstrap.n", "bootstrap.seed", "bootstrap.ci",
                 "completeness_bins", "outputs"]


def load_lineage_config(path: str) -> dict[str, Any]:
    p = Path(path)
    return load_config(p if p.is_absolute() else REPO_ROOT / p, required=REQUIRED_KEYS)


def load_specs(cfg: dict[str, Any]) -> list[EpisodeSpec]:
    eps = load_meme(cfg["dataset"]["path"], cfg["dataset"]["sha256"])
    per_domain = None if cfg["episodes"] == "all" else dict(cfg["episodes"])
    return [build_episode(e) for e in select_episodes(eps, per_domain)]


def run_metadata(cfg: dict[str, Any], t0: float, n_episodes: int) -> dict[str, Any]:
    return {
        "label": "AMU-inspired fact-level lineage-gating adaptation (OUR MEME ADAPTATION; "
                 "not implemented or evaluated by the AMU authors)",
        "completeness_definition": (
            "fraction of ground-truth semantic fact-dependency edges (entity X -> entity Y) that are "
            "recorded. This is DIFFERENT from the published AMU degradation experiment, which "
            "defines completeness as the fraction of columns recorded in each derivation step."),
        "llm_calls": 0, "model": None, "temperature": None,
        "dataset": {**cfg["dataset"], "sha256_verified": sha256_file(REPO_ROOT / cfg["dataset"]["path"])},
        "episodes": cfg["episodes"], "n_episodes": n_episodes,
        "meme_repo_commit": git_commit(REPO_ROOT / "external/meme"),
        "runtime_sec": round(time.time() - t0, 3),
        "environment": environment_info(),
    }


def edge_masks(edges: Sequence[tuple[str, str]], max_exhaustive: int, per_k: int,
               rng: random.Random) -> tuple[str, list[tuple[tuple[str, str], ...]]]:
    """Return (mode, list of removed-edge subsets). Exhaustive when small, else stratified by k."""
    edges = sorted(edges)
    if len(edges) <= max_exhaustive:
        masks = [c for k in range(len(edges) + 1) for c in itertools.combinations(edges, k)]
        return "exhaustive", masks
    masks: list[tuple[tuple[str, str], ...]] = []
    for k in range(len(edges) + 1):
        all_k = None
        from math import comb
        if comb(len(edges), k) <= per_k:
            all_k = list(itertools.combinations(edges, k))
            masks.extend(all_k)
            continue
        seen: set[tuple[tuple[str, str], ...]] = set()
        while len(seen) < per_k:
            seen.add(tuple(sorted(rng.sample(edges, k))))
        masks.extend(sorted(seen))
    return "stratified", masks


def evaluate_mask(spec: EpisodeSpec, removed: Iterable[tuple[str, str]], rule_triggers: bool,
                  oracle_cache: dict[str, Any]) -> dict[str, Any]:
    removed = tuple(sorted(removed))
    rel = spec.relevant_edges()
    recorded = [e for e in spec.gt_edges if e not in set(removed)]
    key = f"{spec.episode_id}:{rule_triggers}"
    if key not in oracle_cache:
        oracle_cache[key] = maintain(spec, spec.gt_edges.keys(), rule_triggers=rule_triggers)
    res = maintain(spec, recorded, rule_triggers=rule_triggers)
    m = evaluate(spec, res, oracle_cache[key])
    n_rel = len(rel)
    n_missing = sum(1 for e in removed if e in set(rel))
    return {
        "episode_id": spec.episode_id, "domain": spec.domain,
        "n_edges": n_rel, "n_missing": n_missing,
        "completeness": (n_rel - n_missing) / n_rel if n_rel else 1.0,
        "missing_edges": [f"{p}->{c}" for p, c in removed],
        **m,
    }


def task_ok(task: dict[str, Any], exclude_flags: set[str]) -> bool:
    return not (set(task["flags"]) & exclude_flags)


def bootstrap_ci(units: dict[str, list[float]], stat: Callable[[list[float]], float],
                 n: int, seed: int, ci: float) -> tuple[float | None, float | None]:
    """Percentile bootstrap over episodes. `units` maps episode -> list of values."""
    keys = sorted(k for k, v in units.items() if v)
    if len(keys) < 2:
        return None, None
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n):
        pick = rng.choice(len(keys), size=len(keys), replace=True)
        pooled = [x for i in pick for x in units[keys[i]]]
        vals.append(stat(pooled))
    lo, hi = np.percentile(vals, [(1 - ci) / 2 * 100, (1 + ci) / 2 * 100])
    return float(lo), float(hi)


def mean(xs: list[float]) -> float | None:
    xs = [x for x in xs if x is not None]
    return float(np.mean(xs)) if xs else None


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str))


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")
