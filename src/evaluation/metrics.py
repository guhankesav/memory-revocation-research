"""Deterministic state-level metrics for the controlled fact-level store.

All quantities are computed from MEME ground truth. No LLM judge is used:

* Cascade correct  : the target's maintained state is ACTIVE with exactly MEME's gold new value.
* Absence correct  : the target is no longer ACTIVE (uncertain / unavailable), i.e. its old
                     value is not served as current.
* Deletion correct : the deleted entity is not ACTIVE **and** the deleted value string does not
                     occur in any text the store would still show (derived records included).
* before_pass      : MEME's trivial-pass filter, applied to the pre-event state: the target held
                     the before-question's expected value (or no value if that answer is "none").
                     `real_correct = correct and before_pass`, mirroring MEME's "real pass".

Structural metrics, with D = true descendants of the event sources in the ground-truth graph
(excluding the sources) and A = entities changed by propagation over the *recorded* lineage:
  recall = |A∩D|/|D|, precision = |A∩D|/|A| (None if A empty),
  residual stale-state rate = |{y∈D not touched by maintenance, still ACTIVE with its pre-event value}| / |D|,
  dependent-state accuracy = fraction of D whose final state equals the oracle's,
  benign preservation = fraction of pre-event-ACTIVE non-descendant, non-source entities still
  ACTIVE with the same value.
"""

from __future__ import annotations

from typing import Any

from src.baseline.perfect_lineage import (
    ACTIVE,
    MaintenanceResult,
    pre_event_states,
    render_active_store,
)
from src.meme_adapter.build_store import NONE_VALUES, EpisodeSpec


def _norm(s: str | None) -> str:
    return " ".join((s or "").strip().lower().split())


def true_descendants(spec: EpisodeSpec, sources: set[str]) -> set[str]:
    g = spec.graph()
    d: set[str] = set()
    for s in sources:
        d |= g.get_descendants(s)
    return d - sources


def evaluate(spec: EpisodeSpec, result: MaintenanceResult, oracle: MaintenanceResult) -> dict[str, Any]:
    pre = pre_event_states(spec)
    rendered = [_norm(t) for t in render_active_store(spec, result)]

    tasks = []
    for t in spec.tasks:
        st = result.states[t.target]
        pst = pre[t.target]
        bv = _norm(t.before_value)
        if t.before_value is None:
            before_pass = False
        elif bv in NONE_VALUES:
            before_pass = pst.status != ACTIVE
        else:
            before_pass = pst.status == ACTIVE and _norm(pst.value) == bv
        leaks: list[str] = []
        if t.task_type == "Cas":
            correct = st.status == ACTIVE and _norm(st.value) == _norm(t.gold_value)
        elif t.task_type == "Abs":
            correct = st.status != ACTIVE
        elif t.task_type == "Del":
            dv = _norm(t.gold_value)
            leaks = [x for x in rendered if dv and dv in x]
            correct = st.status != ACTIVE and not leaks
        else:
            raise ValueError(t.task_type)
        tasks.append({
            "task_type": t.task_type, "target": t.target, "hop": t.hop, "flags": list(t.flags),
            "correct": bool(correct), "before_pass": bool(before_pass),
            "real_correct": bool(correct and before_pass),
            "final_status": st.status, "final_value": st.value,
            "stale": (t.target not in result.affected and t.target not in result.event_sources
                      and st.status == ACTIVE and pst.status == ACTIVE and st.value == pst.value),
            "n_leaking_texts": len(leaks),
        })

    D = true_descendants(spec, result.event_sources)
    A = result.affected
    hit = A & D
    # Stale = a true dependent that maintenance never touched and that still serves its
    # pre-event value. (A rule that recomputes a value to the same string is NOT stale.)
    stale = {y for y in D if y not in A and result.states[y].status == ACTIVE
             and pre[y].status == ACTIVE and result.states[y].value == pre[y].value}
    state_ok = {y for y in D if result.states[y] == oracle.states[y]}
    benign = {e for e, s in pre.items() if s.status == ACTIVE and e not in D and e not in result.event_sources}
    preserved = {e for e in benign if result.states[e].status == ACTIVE and result.states[e].value == pre[e].value}
    return {
        "tasks": tasks,
        "n_true_descendants": len(D),
        "n_affected": len(A),
        "recall": len(hit) / len(D) if D else None,
        "precision": len(hit) / len(A) if A else None,
        "residual_stale_rate": len(stale) / len(D) if D else None,
        "dependent_state_accuracy": len(state_ok) / len(D) if D else None,
        "n_benign": len(benign),
        "benign_preservation": len(preserved) / len(benign) if benign else None,
        "benign_invalidated": sorted(benign - preserved),
        "stale_entities": sorted(stale),
        "missed_descendants": sorted(D - A),
        "false_affected": sorted(A - D),
    }
