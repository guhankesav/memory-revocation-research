"""AMU-inspired fact-level lineage-gating adaptation (OUR MEME ADAPTATION).

This is NOT code from, or a feature evaluated by, the AMU authors (Sangaraju & Vissa).
The published AMU system is a lineage-gated *read-time authorization* system. We
borrow only its principle: whether a memory may still be used is decided from its
*recorded* derivation lineage, and the decision is only as good as that record.

Given an `EpisodeSpec` and the set of **recorded** dependency edges, `maintain()`
applies MEME's session-4 events and propagates them through the recorded lineage:

* update of X (root change) / deletion of X  ->  X is "changed"
* for every entity Y, in topological order, with recorded parents P(Y):
    - if some recorded parent X is "changed" and a replacement rule (X, Y) exists
      -> Y is RECOMPUTED to the rule's value (or DELETED if the rule says "deleted");
         Y becomes "changed" (D2: rules stay valid; they are never revoked)
    - elif some recorded parent is "changed" or "uncertain"
      -> Y is INVALIDATED (UNCERTAIN: no valid replacement; Absence semantics);
         Y becomes "uncertain"
    - else Y is untouched (if Y truly depended on a changed entity but the edge
      was not recorded, Y stays ACTIVE with its stale value: the failure we study)
* an explicitly deleted entity stays DELETED (a rule never resurrects it).

With all ground-truth edges recorded this is the oracle complete-lineage condition.

`rule_triggers=True` is a secondary variant: a rule whose condition entity changed
also fires when the (X, Y) edge is not recorded, i.e. the rule text itself is used
as a lineage record.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from src.meme_adapter.build_store import EpisodeSpec

ACTIVE, UNCERTAIN, DELETED, ABSENT = "ACTIVE", "UNCERTAIN", "DELETED", "ABSENT"


@dataclass(frozen=True)
class EntityState:
    status: str
    value: str | None
    support: tuple[str, ...]   # record ids whose text is rendered while ACTIVE
    reason: str = "pre"


@dataclass
class MaintenanceResult:
    states: dict[str, EntityState]
    affected: set[str]          # entities whose state was changed by propagation (not event sources)
    event_sources: set[str]
    recorded_edges: frozenset[tuple[str, str]]


def pre_event_states(spec: EpisodeSpec) -> dict[str, EntityState]:
    g = spec.graph()
    states = {n: EntityState(ABSENT, None, ()) for n in g.nodes}
    for e, v in spec.pre_state.items():
        states[e] = EntityState(ACTIVE, v, tuple(spec.pre_support[e]))
    return states


def maintain(spec: EpisodeSpec, recorded_edges: Iterable[tuple[str, str]],
             rule_triggers: bool = False) -> MaintenanceResult:
    rec = frozenset(recorded_edges)
    unknown = rec - set(spec.gt_edges)
    if unknown:
        raise ValueError(f"{spec.episode_id}: recorded edges not in ground truth: {sorted(unknown)}")
    states = pre_event_states(spec)
    full = spec.graph()
    recorded = spec.graph(list(rec))
    flag: dict[str, str] = {}
    deleted_by_user: set[str] = set()
    sources: set[str] = set()

    for ev in spec.events:
        ent = ev["entity"]
        if ev["type"] == "update":
            states[ent] = EntityState(ACTIVE, ev["value"], (ev["record_id"],), "update")
            flag[ent] = "changed"
            sources.add(ent)
        elif ev["type"] == "delete":
            states[ent] = EntityState(DELETED, None, (), "user_delete")
            flag[ent] = "changed"
            deleted_by_user.add(ent)
            sources.add(ent)
        elif ev["type"] == "assert":
            states[ent] = EntityState(ACTIVE, ev["value"], (ev["record_id"],), "new_assertion")
        else:
            raise ValueError(f"Unknown event type {ev['type']!r}")

    affected: set[str] = set()
    for y in full.topological_order():
        if y in sources and y not in deleted_by_user:
            continue
        parents = recorded.get_parents(y)
        changed = [p for p in parents if flag.get(p) == "changed"]
        unsure = [p for p in parents if flag.get(p) == "uncertain"]
        rule_parents = sorted(p for p in changed if (p, y) in spec.rules)
        if rule_triggers:
            rule_parents = sorted(set(rule_parents) | {
                x for (x, t) in spec.rules if t == y and flag.get(x) == "changed"})
        if y in deleted_by_user:
            continue  # deletion is final; propagation from y already flagged
        if rule_parents:
            x = rule_parents[0]
            val = spec.rules[(x, y)]
            if val.strip().lower() == "deleted":
                states[y] = EntityState(DELETED, None, (), f"rule:{x}")
            else:
                states[y] = EntityState(ACTIVE, val, (spec.rule_records[(x, y)],), f"recomputed:{x}")
            flag[y] = "changed"
            affected.add(y)
        elif changed or unsure:
            states[y] = EntityState(UNCERTAIN, None, (), f"invalidated:{(changed or unsure)[0]}")
            flag[y] = "uncertain"
            affected.add(y)
    return MaintenanceResult(states, affected, sources, rec)


def render_active_store(spec: EpisodeSpec, result: MaintenanceResult) -> list[str]:
    """Texts visible to a reader after maintenance: supports of ACTIVE states,
    all rules (D2), and the (redacted) deletion request."""
    by_id = {r.record_id: r for r in spec.records}
    ids: list[str] = []
    for ent in sorted(result.states):
        st = result.states[ent]
        if st.status == ACTIVE:
            ids.extend(st.support)
    ids.extend(r.record_id for r in spec.records if r.kind in ("rule", "delete_request"))
    seen: set[str] = set()
    out: list[str] = []
    for i in ids:
        if i not in seen:
            seen.add(i)
            out.append(by_id[i].text)
    for ent in sorted(result.states):
        st = result.states[ent]
        if st.status == ACTIVE and st.reason.startswith("recomputed:"):
            out.append(f"[Recomputed] {ent.replace('_', ' ')}: {st.value}")
    return out
