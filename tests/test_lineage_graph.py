"""Unit + integration tests for src/lineage/graph.py."""
import pytest

from src.lineage.graph import LineageGraph, LineageGraphError


def chain() -> LineageGraph:
    g = LineageGraph()
    for n in ("S", "M1", "M2", "B"):
        g.add_node(n)
    g.add_edge("S", "M1")
    g.add_edge("M1", "M2")
    return g


def test_construction_and_queries():
    g = chain()
    assert g.get_parents("M1") == ["S"]
    assert g.get_children("S") == ["M1"]
    assert g.get_descendants("S") == {"M1", "M2"}
    assert g.get_ancestors("M2") == {"S", "M1"}
    assert g.get_descendants("B") == set()
    assert g.topological_order() == ["B", "S", "M1", "M2"]


def test_errors():
    g = chain()
    with pytest.raises(LineageGraphError, match="Duplicate"):
        g.add_node("S")
    with pytest.raises(LineageGraphError, match="Unknown"):
        g.add_edge("S", "nope")
    with pytest.raises(LineageGraphError, match="cycle"):
        g.add_edge("M2", "S")
    with pytest.raises(LineageGraphError, match="Self-loop"):
        g.add_edge("S", "S")
    with pytest.raises(LineageGraphError, match="No edge"):
        g.remove_edge("S", "M2")


def test_edge_removal_changes_descendants():
    g = chain()
    g.remove_edge("M1", "M2")
    assert g.get_descendants("S") == {"M1"}
    h = chain().copy_with_edges([("S", "M1")])
    assert h.get_descendants("S") == {"M1"} and h.nodes == chain().nodes


def test_integration_revoke_S_blocks_M1_M2():
    """S -> M1 -> M2; revoke S => S revoked, M1 and M2 blocked, unrelated B untouched."""
    g = chain()
    blocked = g.revoke("S")
    assert blocked == {"M1", "M2"}
    assert g.is_revoked("S") and not g.is_revoked("M1")
    assert g.is_blocked("M1") and g.is_blocked("M2")
    assert not g.is_blocked("B")


def test_integration_missing_edge_lets_M2_survive():
    g = chain().copy_with_edges([("S", "M1")])
    assert g.revoke("S") == {"M1"}
    assert g.is_blocked("M1") and not g.is_blocked("M2")


def test_to_dict_roundtrip_fields():
    d = chain().to_dict()
    assert {n["node_id"] for n in d["nodes"]} == {"S", "M1", "M2", "B"}
    assert {(e["parent"], e["child"]) for e in d["edges"]} == {("S", "M1"), ("M1", "M2")}
