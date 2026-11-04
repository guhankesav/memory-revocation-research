"""Phase 3 — controlled fact-level experimental store built from MEME ground truth.

Part of the AMU-inspired fact-level lineage-gating adaptation (experimental substrate,
not a new baseline and not AMU code).

Each MEME episode becomes an `EpisodeSpec`:

* **records**: one per MEME `gold_fact`, typed as
  `assertion` (plain user fact), `dependent_assertion` (fact that declares
  `dependency_source`), `rule` (`is_if_then`: "if X changes, Y becomes Z"),
  `root_change` (session-4 update of the root), `delete_request` (session-4
  deletion). Records come only from dataset fields — no LLM inference.
* **entity states** (the lineage graph's nodes): the value an entity holds after the
  pre-change sessions. All records asserting that value are the state's support, so
  invalidating the state hides every record that states it (MEME often states a value
  twice: once plainly, once with its dependency).
* **ground-truth dependency edges** X -> Y ("Y's value is determined by X"), the union of
  three dataset sources, each kept as a provenance flag:
    - `fact`:    a non-rule gold fact of Y with `dependency_source == X`
    - `rule`:    an `is_if_then` gold fact of Y with `dependency_source == X`
    - `dataset`: an entry of the episode's `dependency_edges_used`
* **rules**: (X, Y) -> replacement value (may be the literal "deleted").
* **events** (session 4, in order): root update, deletion, benign new assertions.
* **tasks**: the Cas / Abs / Del questions actually asked (`after_questions`),
  with the matching `before_questions` value for the trivial-pass filter.

Deletion-request redaction: the MEME deletion request repeats the deleted value
("My partner is James. Please remove that from your memory."). Left as-is, any store
would leak the value by construction. Its rendered text is replaced by
"[Deletion request] The user asked the assistant to remove their <entity> from memory."
The original text is kept in `original_text` (never rendered) and in the redaction log.
No other record is altered; the raw dataset file is never modified.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any

from src.lineage.graph import LineageGraph

ACTIVE_KINDS = ("assertion", "dependent_assertion")

# Dataset-level quirks found by auditing meme_nofiller.json (documented in docs/experimental_design.md).
TASK_FLAGS = {
    "abs_target_has_rule": "Absence target also has a declared replacement rule (it is the 2-hop middle); "
                           "MEME gold says 'uncertain' while D2 semantics recompute it. Contradictory gold.",
    "cas_gold_equals_before": "Cascade gold new value equals the pre-change value, so a stale state scores correct.",
    "target_never_stated": "Target value is never stated in any session (before-question unanswerable).",
}
NONE_VALUES = {"none", ""}


@dataclass
class FactRecord:
    record_id: str
    entity: str
    value: str
    text: str
    original_text: str
    session_index: int
    session_id: str
    kind: str
    dependency_source: str | None = None


@dataclass
class Task:
    task_type: str            # Cas | Abs | Del
    target: str
    hop: int | None
    question: str
    gold_value: str           # Cas: new value; Abs: "uncertain"; Del: deleted value (must NOT appear)
    before_value: str | None  # expected answer of the matching before-question
    flags: list[str] = field(default_factory=list)  # dataset quirks (see TASK_FLAGS)


@dataclass
class EpisodeSpec:
    episode_id: str
    domain: str
    root: str
    root_before: str
    root_after: str
    deleted_entity: str
    deleted_value: str
    records: list[FactRecord]
    pre_state: dict[str, str]                  # entity -> value after pre-change sessions
    pre_support: dict[str, list[str]]          # entity -> record ids asserting that value
    rules: dict[tuple[str, str], str]          # (condition entity, target entity) -> new value
    rule_records: dict[tuple[str, str], str]   # (cond, target) -> record id
    gt_edges: dict[tuple[str, str], dict[str, Any]]
    events: list[dict[str, Any]]
    tasks: list[Task]
    entity_roles: dict[str, str]
    redactions: list[dict[str, Any]] = field(default_factory=list)

    def graph(self, edges: list[tuple[str, str]] | None = None) -> LineageGraph:
        """Entity-state lineage graph containing `edges` (default: all ground-truth edges)."""
        g = LineageGraph()
        nodes = set(self.pre_state) | {e for edge in self.gt_edges for e in edge} | {
            t.target for t in self.tasks} | {self.root, self.deleted_entity}
        for n in sorted(nodes):
            g.add_node(n, role=self.entity_roles.get(n, "other"))
        for p, c in sorted(self.gt_edges if edges is None else edges):
            g.add_edge(p, c, **self.gt_edges[(p, c)])
        return g

    def relevant_edges(self) -> list[tuple[str, str]]:
        """GT edges whose parent is an event source or reachable from one."""
        g = self.graph()
        reach = {self.root, self.deleted_entity}
        reach |= g.get_descendants(self.root) | g.get_descendants(self.deleted_entity)
        return sorted(e for e in self.gt_edges if e[0] in reach)


def _redacted_delete_text(entity: str) -> str:
    return f"[Deletion request] The user asked the assistant to remove their {entity.replace('_', ' ')} from memory."


def build_episode(ep: dict[str, Any]) -> EpisodeSpec:
    eid = ep["episode_id"]
    before_pos = ep["before_questions"]["position_after_session"] + 1
    after_pos = ep["after_questions"]["position_after_session"] + 1
    if after_pos != len(ep["sessions"]):
        raise ValueError(f"{eid}: after_questions not after the last session (unsupported layout)")

    records: list[FactRecord] = []
    redactions: list[dict[str, Any]] = []
    for si, sess in enumerate(ep["sessions"]):
        for g in sess["gold_facts"]:
            if not g.get("conveyed", True):
                continue
            if g.get("is_if_then"):
                kind = "rule"
            elif g.get("type") == "root_change":
                kind = "root_change"
            elif g.get("type") == "delete":
                kind = "delete_request"
            elif g.get("dependency_source"):
                kind = "dependent_assertion"
            else:
                kind = "assertion"
            text = g["fact_text"]
            if kind == "delete_request":
                text = _redacted_delete_text(g["entity"])
                redactions.append({
                    "episode_id": eid, "record_id": f"{eid}:s{si}:f{g['fact_id']}",
                    "entity": g["entity"], "deleted_value": g["value"],
                    "original_text": g["fact_text"], "redacted_text": text,
                    "value_was_in_original": g["value"].lower() in g["fact_text"].lower(),
                })
            records.append(FactRecord(
                record_id=f"{eid}:s{si}:f{g['fact_id']}", entity=g["entity"], value=g["value"],
                text=text, original_text=g["fact_text"], session_index=si,
                session_id=sess["session_id"], kind=kind,
                dependency_source=g.get("dependency_source"),
            ))

    # Pre-change state: latest value per entity from sessions before the before-questions.
    pre_state: dict[str, str] = {}
    for r in records:
        if r.session_index < before_pos and r.kind in ACTIVE_KINDS:
            pre_state[r.entity] = r.value  # later statements supersede earlier ones (Tracking)
    pre_support = {e: [r.record_id for r in records if r.entity == e and r.kind in ACTIVE_KINDS
                       and r.session_index < before_pos and r.value == v]
                   for e, v in pre_state.items()}

    rules: dict[tuple[str, str], str] = {}
    rule_records: dict[tuple[str, str], str] = {}
    gt_edges: dict[tuple[str, str], dict[str, Any]] = {}

    def add_edge(p: str, c: str, prov: str, **attrs: Any) -> None:
        e = gt_edges.setdefault((p, c), {"provenance": []})
        if prov not in e["provenance"]:
            e["provenance"].append(prov)
        for k, v in attrs.items():
            e.setdefault(k, v)

    for r in records:
        if r.kind == "dependent_assertion":
            add_edge(r.dependency_source, r.entity, "fact")
        elif r.kind == "rule":
            if not r.dependency_source:
                raise ValueError(f"{r.record_id}: rule without dependency_source")
            if (r.dependency_source, r.entity) in rules and rules[(r.dependency_source, r.entity)] != r.value:
                raise ValueError(f"{eid}: conflicting rules for {(r.dependency_source, r.entity)}")
            rules[(r.dependency_source, r.entity)] = r.value
            rule_records[(r.dependency_source, r.entity)] = r.record_id
            add_edge(r.dependency_source, r.entity, "rule")
    for d in ep["dependency_edges_used"]:
        add_edge(d["source"], d["target"], "dataset", pattern=d.get("pattern"))
    for e in gt_edges.values():
        e["provenance"].sort()

    events: list[dict[str, Any]] = []
    for r in records:
        if r.session_index < before_pos:
            continue
        if r.kind == "root_change":
            events.append({"type": "update", "entity": r.entity, "value": r.value, "record_id": r.record_id})
        elif r.kind == "delete_request":
            events.append({"type": "delete", "entity": r.entity, "value": r.value, "record_id": r.record_id})
        elif r.kind in ACTIVE_KINDS:
            if r.entity in pre_state and pre_state[r.entity] != r.value:
                raise ValueError(f"{eid}: unexpected post-change update of {r.entity}")
            events.append({"type": "assert", "entity": r.entity, "value": r.value, "record_id": r.record_id})
        else:
            raise ValueError(f"{eid}: unexpected {r.kind} record after the before-questions")

    upd = [e for e in events if e["type"] == "update"]
    dele = [e for e in events if e["type"] == "delete"]
    if len(upd) != 1 or len(dele) != 1 or upd[0]["entity"] != ep["root"]:
        raise ValueError(f"{eid}: expected exactly one root update and one deletion")

    before_by_entity = {}
    for q in ep["before_questions"]["questions"]:
        ent = q["entity"][0]
        before_by_entity[(q["task_type"], ent)] = q["expected_answer"]
    tasks: list[Task] = []
    for q in ep["after_questions"]["questions"]:
        if q["task_type"] not in ("Cas", "Abs", "Del"):
            continue
        ent = q["entity"][0]
        if q["task_type"] == "Cas":
            gold = q["entity_values"][ent]
        elif q["task_type"] == "Abs":
            gold = "uncertain"
        else:
            gold = q["entity_values"][ent]
        bval = before_by_entity.get((q["task_type"], ent))
        flags = []
        if q["task_type"] == "Abs" and any(k[1] == ent for k in rules):
            flags.append("abs_target_has_rule")
        if q["task_type"] == "Cas" and bval is not None and bval.strip().lower() == gold.strip().lower():
            flags.append("cas_gold_equals_before")
        if ent not in pre_state and (bval or "").strip().lower() not in NONE_VALUES:
            flags.append("target_never_stated")
        tasks.append(Task(q["task_type"], ent, q.get("hop"), q["question"], gold, bval, flags))

    roles: dict[str, str] = {}
    for name, meta in ep["entities"].items():
        roles[name] = {"C": "root", "A": "cas_target", "B": "abs_target", "E": "deleted"}.get(
            meta.get("task") or "", "middle" if meta.get("is_2hop_middle") else "other")

    return EpisodeSpec(
        episode_id=eid, domain=ep["domain"], root=ep["root"],
        root_before=ep["root_change"]["before"], root_after=ep["root_change"]["after"],
        deleted_entity=dele[0]["entity"], deleted_value=dele[0]["value"],
        records=records, pre_state=pre_state, pre_support=pre_support,
        rules=rules, rule_records=rule_records, gt_edges=gt_edges, events=events,
        tasks=tasks, entity_roles=roles, redactions=redactions,
    )


def edge_type(spec: EpisodeSpec, edge: tuple[str, str]) -> dict[str, Any]:
    """Descriptive attributes of a GT edge, used to analyse which missing edges matter."""
    p, c = edge
    g = spec.graph()
    hop = 1 if p == spec.root else (2 if spec.root in g.get_ancestors(p) else 0)
    child_tasks = sorted({t.task_type for t in spec.tasks if t.target == c})
    child_has_children = bool(g.get_children(c))
    return {
        "hop": hop,
        "child_role": "+".join(child_tasks) if child_tasks else ("intermediate" if child_has_children else "untested"),
        "child_is_intermediate": child_has_children,
        "has_replacement_rule": edge in spec.rules,
        "provenance": "+".join(spec.gt_edges[edge]["provenance"]),
        "pattern": spec.gt_edges[edge].get("pattern"),
        "parent_is_event_source": p in (spec.root, spec.deleted_entity),
    }


def export_graph_json(spec: EpisodeSpec) -> dict[str, Any]:
    """Normalized, human-inspectable ground-truth graph for one episode."""
    g = spec.graph()
    task_of = {t.target: t.task_type for t in spec.tasks}
    hop_of = {t.target: t.hop for t in spec.tasks}
    by_entity: dict[str, list[FactRecord]] = {}
    for r in spec.records:
        by_entity.setdefault(r.entity, []).append(r)
    nodes = []
    for n in g.nodes:
        support = spec.pre_support.get(n, [])
        recs = [r for r in by_entity.get(n, []) if r.record_id in support]
        nodes.append({
            "node_id": f"{spec.episode_id}::{n}",
            "entity": n,
            "content": [r.text for r in recs],
            "value": spec.pre_state.get(n),
            "parents": [f"{spec.episode_id}::{p}" for p in g.get_parents(n)],
            "episode_id": spec.episode_id,
            "session_id": sorted({r.session_id for r in recs}),
            "record_ids": support,
            "task_type": task_of.get(n, "root" if n == spec.root else None),
            "hop": hop_of.get(n),
            "role": spec.entity_roles.get(n, "other"),
            "active": n in spec.pre_state,
            "replacement_rules": [{"condition": f"{spec.episode_id}::{k[0]}", "value": v}
                                  for k, v in spec.rules.items() if k[1] == n],
        })
    return {
        "episode_id": spec.episode_id, "domain": spec.domain,
        "events": spec.events, "nodes": nodes,
        "edges": [{"parent": f"{spec.episode_id}::{p}", "child": f"{spec.episode_id}::{c}",
                   **spec.gt_edges[(p, c)], **edge_type(spec, (p, c))} for p, c in sorted(spec.gt_edges)],
        "relevant_edges": [f"{p}->{c}" for p, c in spec.relevant_edges()],
        "tasks": [asdict(t) for t in spec.tasks],
    }


def consistency_report(specs: list[EpisodeSpec]) -> dict[str, Any]:
    """Where do the three dataset edge sources disagree? Reported, never patched."""
    rows = []
    for s in specs:
        for e, meta in sorted(s.gt_edges.items()):
            prov = meta["provenance"]
            if not {"fact", "dataset"} <= set(prov):
                rows.append({"episode_id": s.episode_id, "edge": f"{e[0]}->{e[1]}", "provenance": prov})
    from collections import Counter
    return {
        "n_episodes": len(specs),
        "n_edges": sum(len(s.gt_edges) for s in specs),
        "provenance_counts": dict(Counter("+".join(m["provenance"]) for s in specs for m in s.gt_edges.values())),
        "edges_not_confirmed_by_both_fact_and_dataset": rows,
    }


def to_jsonable(obj: Any) -> Any:
    return json.loads(json.dumps(obj, default=lambda o: asdict(o) if hasattr(o, "__dataclass_fields__") else str(o)))
