"""Tests for the controlled store (Phase 3), maintenance (Phase 4), masks + metrics (Phase 5)."""
import random
from pathlib import Path

import pytest

from src.baseline.perfect_lineage import ACTIVE, DELETED, UNCERTAIN, maintain, render_active_store
from src.evaluation.metrics import evaluate
from src.experiments.common import edge_masks, evaluate_mask
from src.meme_adapter.build_store import build_episode
from src.utils.run_metadata import REPO_ROOT

ALL = lambda spec: list(spec.gt_edges)


def test_build_edges_rules_redaction(mini_episode):
    s = build_episode(mini_episode)
    assert set(s.gt_edges) == {("R", "A"), ("R", "B"), ("R", "M"), ("M", "C"), ("M", "D")}
    assert s.gt_edges[("R", "A")]["provenance"] == ["dataset", "fact", "rule"]
    assert s.rules == {("R", "A"): "a1", ("R", "M"): "m1", ("M", "C"): "c1"}
    assert s.pre_state["M"] == "m0" and len(s.pre_support["M"]) == 2  # stated twice -> one state
    (red,) = s.redactions
    assert red["value_was_in_original"] and "x-secret" not in red["redacted_text"]
    assert all("x-secret" not in r.text for r in s.records if r.kind == "delete_request")
    assert [t.flags for t in s.tasks] == [[]] * 5


def test_complete_lineage_oracle(mini_episode):
    s = build_episode(mini_episode)
    r = maintain(s, ALL(s))
    st = r.states
    assert (st["R"].status, st["R"].value) == (ACTIVE, "r1")
    assert (st["A"].status, st["A"].value) == (ACTIVE, "a1")       # Cascade hop1 recomputed via rule
    assert st["B"].status == UNCERTAIN                              # Absence hop1
    assert (st["M"].status, st["M"].value) == (ACTIVE, "m1")
    assert (st["C"].status, st["C"].value) == (ACTIVE, "c1")       # Cascade hop2
    assert st["D"].status == UNCERTAIN                              # Absence hop2
    assert st["X"].status == DELETED and st["Z"].value == "z0"
    m = evaluate(s, r, r)
    assert all(t["correct"] and t["before_pass"] for t in m["tasks"])
    assert m["recall"] == 1.0 and m["precision"] == 1.0 and m["residual_stale_rate"] == 0.0
    assert m["benign_preservation"] == 1.0
    assert not any("x-secret" in x for x in render_active_store(s, r))
    assert any("If R changes, A will be a1" in x for x in render_active_store(s, r))  # D2: rules kept


def test_missing_edge_leaves_stale_state_and_subtree(mini_episode):
    s = build_episode(mini_episode)
    oracle = maintain(s, ALL(s))
    r = maintain(s, [e for e in ALL(s) if e != ("R", "M")])
    assert r.states["M"].value == "m0" and r.states["C"].value == "c0" and r.states["D"].value == "d0"
    m = evaluate(s, r, oracle)
    by = {t["target"]: t["correct"] for t in m["tasks"]}
    assert by == {"A": True, "B": True, "C": False, "D": False, "X": True}
    assert m["recall"] == pytest.approx(2 / 5) and m["precision"] == 1.0
    assert m["residual_stale_rate"] == pytest.approx(3 / 5)
    assert m["stale_entities"] == ["C", "D", "M"] and m["benign_preservation"] == 1.0


def test_rule_triggers_variant_recovers_cascade_not_absence(mini_episode):
    s = build_episode(mini_episode)
    r = maintain(s, [e for e in ALL(s) if e not in {("R", "A"), ("R", "B")}], rule_triggers=True)
    assert r.states["A"].value == "a1"          # rule text acts as lineage
    assert r.states["B"].value == "b0"          # no rule -> stays stale


def test_no_lineage_is_source_only(mini_episode):
    s = build_episode(mini_episode)
    r = maintain(s, [])
    assert r.affected == set() and r.states["X"].status == DELETED
    m = evaluate(s, r, maintain(s, ALL(s)))
    assert m["recall"] == 0.0 and m["precision"] is None and m["residual_stale_rate"] == 1.0


def test_deleted_value_leak_through_stale_descendant(mini_episode):
    """If a dependent record quotes a deleted value, a missing edge leaks it (sw_019/sw_037 pattern)."""
    ep = mini_episode
    ep["sessions"][3]["gold_facts"].append(
        {"fact_id": 9, "entity": "W", "value": "w0", "fact_text": "W is w0 because X is x-secret",
         "original_seed": "", "conveyed_in_turn": 1, "conveyed": True, "has_dependency": True,
         "dependency_source": "X"})
    s = build_episode(ep)
    ok = evaluate(s, maintain(s, ALL(s)), maintain(s, ALL(s)))
    bad = evaluate(s, maintain(s, [e for e in ALL(s) if e != ("X", "W")]), maintain(s, ALL(s)))
    del_ok = [t for t in ok["tasks"] if t["task_type"] == "Del"][0]
    del_bad = [t for t in bad["tasks"] if t["task_type"] == "Del"][0]
    assert del_ok["correct"] and not del_bad["correct"] and del_bad["n_leaking_texts"] == 1


def test_unknown_recorded_edge_rejected(mini_episode):
    s = build_episode(mini_episode)
    with pytest.raises(ValueError, match="not in ground truth"):
        maintain(s, [("A", "R")])


def test_edge_masks_exhaustive_and_stratified():
    edges = [(str(i), str(i + 1)) for i in range(4)]
    mode, masks = edge_masks(edges, 10, 5, random.Random(0))
    assert mode == "exhaustive" and len(masks) == 16 and len(set(masks)) == 16
    edges = [(str(i), str(i + 1)) for i in range(12)]
    mode, masks = edge_masks(edges, 10, 5, random.Random(0))
    assert mode == "stratified"
    by_k = {}
    for m in masks:
        by_k.setdefault(len(m), set()).add(m)
    assert len(by_k[0]) == 1 and len(by_k[12]) == 1 and len(by_k[1]) == 5 and len(by_k[6]) == 5
    assert masks == edge_masks(edges, 10, 5, random.Random(0))[1]  # deterministic


def test_evaluate_mask_completeness(mini_episode):
    s = build_episode(mini_episode)
    row = evaluate_mask(s, [("R", "B"), ("M", "D")], False, {})
    assert row["n_edges"] == 5 and row["n_missing"] == 2 and row["completeness"] == pytest.approx(0.6)


@pytest.mark.skipif(not (REPO_ROOT / "data/meme_raw/meme_nofiller.json").exists(), reason="dataset not downloaded")
def test_real_dataset_oracle_failures_are_all_flagged():
    from src.meme_adapter.load import load_meme
    specs = [build_episode(e) for e in load_meme("data/meme_raw/meme_nofiller.json")]
    assert len(specs) == 100
    for s in specs:
        o = maintain(s, ALL(s))
        for t in evaluate(s, o, o)["tasks"]:
            assert t["correct"] or t["flags"], (s.episode_id, t)


def test_complete_lineage_summary_counts_each_task_once(mini_episode):
    """Regression: Del has no hop, so its per-hop key equals its type key; it must be counted once."""
    from src.experiments.complete_lineage import summarize
    s = build_episode(mini_episode)
    rows = [evaluate_mask(s, [], False, {})]
    acc = summarize(rows, set())["task_accuracy"]
    assert acc["Del"]["n_all"] == 1 and acc["Cas"]["n_all"] == 2 and acc["Cas_hop1"]["n_all"] == 1
