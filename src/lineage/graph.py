"""Generic lineage (provenance) graph: a DAG of node ids with parent -> child edges.

This is a plain data structure used by the AMU-inspired fact-level lineage-gating adaptation. It is not code from
the AMU authors.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Iterable


class LineageGraphError(ValueError):
    """Raised for unknown nodes, duplicate nodes, or edges that would create a cycle."""


@dataclass
class Node:
    node_id: str
    attrs: dict[str, Any] = field(default_factory=dict)
    revoked: bool = False


class LineageGraph:
    """Directed acyclic graph; an edge parent -> child means "child was derived from parent"."""

    def __init__(self) -> None:
        self._nodes: dict[str, Node] = {}
        self._children: dict[str, set[str]] = {}
        self._parents: dict[str, set[str]] = {}
        self._edge_attrs: dict[tuple[str, str], dict[str, Any]] = {}

    # ---- construction -------------------------------------------------
    def add_node(self, node_id: str, **attrs: Any) -> None:
        if node_id in self._nodes:
            raise LineageGraphError(f"Duplicate node id: {node_id!r}")
        self._nodes[node_id] = Node(node_id, dict(attrs))
        self._children[node_id] = set()
        self._parents[node_id] = set()

    def has_node(self, node_id: str) -> bool:
        return node_id in self._nodes

    def add_edge(self, parent: str, child: str, **attrs: Any) -> None:
        self._require(parent)
        self._require(child)
        if parent == child:
            raise LineageGraphError(f"Self-loop on {parent!r}")
        if child in self._children[parent]:
            self._edge_attrs[(parent, child)].update(attrs)
            return
        if parent in self.get_descendants(child):
            raise LineageGraphError(f"Edge {parent!r}->{child!r} would create a cycle")
        self._children[parent].add(child)
        self._parents[child].add(parent)
        self._edge_attrs[(parent, child)] = dict(attrs)

    def remove_edge(self, parent: str, child: str) -> None:
        if child not in self._children.get(parent, set()):
            raise LineageGraphError(f"No edge {parent!r}->{child!r}")
        self._children[parent].discard(child)
        self._parents[child].discard(parent)
        del self._edge_attrs[(parent, child)]

    # ---- queries -------------------------------------------------------
    @property
    def nodes(self) -> list[str]:
        return sorted(self._nodes)

    @property
    def edges(self) -> list[tuple[str, str]]:
        return sorted(self._edge_attrs)

    def node_attrs(self, node_id: str) -> dict[str, Any]:
        self._require(node_id)
        return self._nodes[node_id].attrs

    def edge_attrs(self, parent: str, child: str) -> dict[str, Any]:
        try:
            return self._edge_attrs[(parent, child)]
        except KeyError:
            raise LineageGraphError(f"No edge {parent!r}->{child!r}") from None

    def get_parents(self, node_id: str) -> list[str]:
        self._require(node_id)
        return sorted(self._parents[node_id])

    def get_children(self, node_id: str) -> list[str]:
        self._require(node_id)
        return sorted(self._children[node_id])

    def get_descendants(self, node_id: str) -> set[str]:
        """All nodes reachable from `node_id` (excluding itself)."""
        self._require(node_id)
        seen: set[str] = set()
        q = deque(self._children[node_id])
        while q:
            n = q.popleft()
            if n in seen:
                continue
            seen.add(n)
            q.extend(self._children[n])
        return seen

    def topological_order(self, subset: Iterable[str] | None = None) -> list[str]:
        """Deterministic (lexicographic tie-break) topological order of `subset` (default: all)."""
        keep = set(self._nodes) if subset is None else set(subset)
        indeg = {n: sum(1 for p in self._parents[n] if p in keep) for n in keep}
        ready = sorted(n for n, d in indeg.items() if d == 0)
        out: list[str] = []
        while ready:
            n = ready.pop(0)
            out.append(n)
            for c in sorted(self._children[n]):
                if c in keep:
                    indeg[c] -= 1
                    if indeg[c] == 0:
                        ready.append(c)
                        ready.sort()
        return out

    # ---- revocation (simple AMU-inspired gating semantics) ----------------
    def revoke(self, node_id: str) -> set[str]:
        """Mark `node_id` revoked; return the descendants that are therefore blocked."""
        self._require(node_id)
        self._nodes[node_id].revoked = True
        return self.get_descendants(node_id)

    def is_revoked(self, node_id: str) -> bool:
        self._require(node_id)
        return self._nodes[node_id].revoked

    def is_blocked(self, node_id: str) -> bool:
        """True if the node or any ancestor is revoked."""
        self._require(node_id)
        if self._nodes[node_id].revoked:
            return True
        return any(self._nodes[a].revoked for a in self.get_ancestors(node_id))

    def get_ancestors(self, node_id: str) -> set[str]:
        self._require(node_id)
        seen: set[str] = set()
        q = deque(self._parents[node_id])
        while q:
            n = q.popleft()
            if n in seen:
                continue
            seen.add(n)
            q.extend(self._parents[n])
        return seen

    # ---- utilities ------------------------------------------------------
    def copy_with_edges(self, keep_edges: Iterable[tuple[str, str]]) -> "LineageGraph":
        """New graph with the same nodes and only `keep_edges` (each must exist here)."""
        g = LineageGraph()
        for n in self.nodes:
            g.add_node(n, **self._nodes[n].attrs)
        for p, c in keep_edges:
            g.add_edge(p, c, **self.edge_attrs(p, c))
        return g

    def to_dict(self) -> dict[str, Any]:
        return {
            "nodes": [{"node_id": n, "parents": self.get_parents(n), "revoked": self._nodes[n].revoked,
                       **self._nodes[n].attrs} for n in self.nodes],
            "edges": [{"parent": p, "child": c, **self._edge_attrs[(p, c)]} for p, c in self.edges],
        }

    def _require(self, node_id: str) -> None:
        if node_id not in self._nodes:
            raise LineageGraphError(f"Unknown node: {node_id!r}")
