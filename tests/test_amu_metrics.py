"""Unit tests for AMU result extraction / comparison (Phase 1)."""
import csv
import json
from pathlib import Path

import pytest

from src.baseline.amu_metrics import compare, extract_degradation, extract_simulate


def _write_sim(d: Path, blocked: int) -> None:
    with open(d / "results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["system", "events", "leak_rate_pct", "reuse_rate_pct", "conflict_recall_pct", "blocked_count"])
        w.writerow(["no_memory", 120, 0.0, 0.0, "", 0])
        w.writerow(["lineage_aware", 120, 0.0, 83.3, 100.0, blocked])
    with open(d / "sweep_summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["system", "leak_mean", "leak_sd", "reuse_mean", "reuse_sd", "conflict_recall_mean"])
        w.writerow(["lineage_aware", 0.0, 0.0, 82.61, 2.29, 100.0])


def test_extract_simulate_skips_empty_cells(tmp_path):
    _write_sim(tmp_path, 15)
    m = extract_simulate(tmp_path)
    assert m["seed42.lineage_aware.blocked_count"] == 15
    assert "seed42.no_memory.conflict_recall_pct" not in m
    assert m["sweep30.lineage_aware.reuse_mean"] == pytest.approx(82.61)


def test_compare_exact_match():
    r = compare({"a": 1.0, "b": 2.0}, {"a": 1.0, "b": 2.0})
    assert r["all_match"] and r["mismatched_metrics"] == []
    assert r["absolute_difference"] == {"a": 0.0, "b": 0.0}


def test_compare_detects_difference_and_missing():
    r = compare({"a": 15.0, "only_expected": 1.0}, {"a": 19.0, "only_ours": 2.0})
    assert r["absolute_difference"]["a"] == 4.0
    assert r["mismatched_metrics"] == ["a"]
    assert set(r["metrics_missing_on_one_side"]) == {"only_expected", "only_ours"}
    assert not r["all_match"]


def test_compare_tolerance():
    assert compare({"a": 1.0}, {"a": 1.004}, tolerance=0.01)["all_match"]
    assert not compare({"a": 1.0}, {"a": 1.02}, tolerance=0.01)["all_match"]


def test_extract_degradation(tmp_path):
    data = {"synthetic": {"0.5": {"leak_mean": 16.28, "leak_sd": 3.3, "reuse_mean": 95.17, "reuse_sd": 0.69}}}
    (tmp_path / "degradation_results.json").write_text(json.dumps(data))
    m = extract_degradation(tmp_path)
    assert m == {"synthetic.c0.5.leak_mean": 16.28, "synthetic.c0.5.leak_sd": 3.3,
                 "synthetic.c0.5.reuse_mean": 95.17, "synthetic.c0.5.reuse_sd": 0.69}
