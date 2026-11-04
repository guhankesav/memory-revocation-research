"""Extract comparable metrics from the AMU authors' result files.

Each extractor takes a directory holding the authors' output files and returns
a flat ``{metric_name: number}`` dict. The same extractor is applied to
(a) the files the authors committed and (b) the files our run regenerated,
so the comparison is like-for-like.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Callable

Metrics = dict[str, float]


def _num(v: str | float | int | None) -> float | None:
    if v is None or v == "":
        return None
    return float(v)


def extract_simulate(d: Path) -> Metrics:
    m: Metrics = {}
    with open(d / "results.csv") as f:
        for row in csv.DictReader(f):
            s = row["system"]
            for k in ("leak_rate_pct", "reuse_rate_pct", "conflict_recall_pct", "blocked_count"):
                v = _num(row[k])
                if v is not None:
                    m[f"seed42.{s}.{k}"] = v
    with open(d / "sweep_summary.csv") as f:
        for row in csv.DictReader(f):
            s = row["system"]
            for k in ("leak_mean", "leak_sd", "reuse_mean", "reuse_sd", "conflict_recall_mean"):
                v = _num(row[k])
                if v is not None:
                    m[f"sweep30.{s}.{k}"] = v
    return m


def extract_tpch(d: Path) -> Metrics:
    data = json.loads((d / "tpch_results.json").read_text())
    m: Metrics = {}
    for sysname in ("naive", "la"):
        for k, v in data[sysname].items():
            m[f"{sysname}.{k}"] = float(v)
    return m


def extract_degradation(d: Path) -> Metrics:
    data = json.loads((d / "degradation_results.json").read_text())
    m: Metrics = {}
    for schema, levels in data.items():
        for level, s in levels.items():
            for k in ("leak_mean", "leak_sd", "reuse_mean", "reuse_sd"):
                m[f"{schema}.c{level}.{k}"] = float(s[k])
    return m


def extract_adversarial(d: Path) -> Metrics:
    data = json.loads((d / "adversarial_lineage_results.json").read_text())
    m: Metrics = {}
    for gate in ("stock_gate", "closure_gate"):
        for k, v in data[gate].items():
            m[f"{gate}.{k}"] = float(v)
    return m


EXTRACTORS: dict[str, Callable[[Path], Metrics]] = {
    "simulate": extract_simulate,
    "tpch": extract_tpch,
    "degradation": extract_degradation,
    "adversarial": extract_adversarial,
}


def compare(expected: Metrics, ours: Metrics, tolerance: float = 0.0) -> dict:
    """Per-metric absolute difference plus a match verdict.

    Keys present in only one side are reported, never silently dropped.
    """
    keys = sorted(set(expected) | set(ours))
    abs_diff: dict[str, float | None] = {}
    mismatched: list[str] = []
    missing: list[str] = []
    for k in keys:
        if k not in expected or k not in ours:
            abs_diff[k] = None
            missing.append(k)
            continue
        diff = round(abs(ours[k] - expected[k]), 10)
        abs_diff[k] = diff
        if diff > tolerance:
            mismatched.append(k)
    return {
        "absolute_difference": abs_diff,
        "mismatched_metrics": mismatched,
        "metrics_missing_on_one_side": missing,
        "n_metrics": len(keys),
        "all_match": not mismatched and not missing,
    }
