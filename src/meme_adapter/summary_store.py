"""Phase 6 data layer: LLM summary notes, their provenance, and capture checks.

Part of the AMU-inspired fact-level lineage-gating adaptation (ours; not AMU authors' code).

* `SummaryRecord`: one LLM-generated memory note per pre-change session. Generated ONCE,
  stored in summaries.jsonl, and reused verbatim by every provenance condition.
  `all_source_entities` (= complete provenance) are the entities whose MEME gold facts the
  source session conveys: the note is derived from that whole session.
* `ProvenanceVariant`: the parents actually *recorded* for a note under a condition:
    complete_provenance  recorded = all_source_entities
    partial_provenance   recorded = all_source_entities minus a NON-EMPTY, PROPER subset
                         (never all parents: recorded set stays non-empty)
    no_provenance        recorded = []   (source = "agent_generated")
* A note is BLOCKED iff any recorded parent is invalid after maintenance (updated, deleted,
  recomputed, or uncertain). A partial variant therefore keeps a note alive iff the omitted
  parents include every invalid parent of that note.
* Capture checks: exact (normalized substring) and, separately, a plan of semantic checks
  that an LLM evaluator answers later. The two are never merged in storage.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import random
from dataclasses import asdict, dataclass, field
from math import comb
from pathlib import Path
from typing import Any, Iterable

from src.meme_adapter.build_store import EpisodeSpec

CONDITIONS = ("no_summary", "complete_provenance", "partial_provenance", "no_provenance")
SEMANTIC_ITEMS = ("old_root_value", "dependent_old_value", "deleted_value", "replacement_value")


@dataclass(frozen=True)
class SummaryRecord:
    summary_id: str                      # "<episode_id>:s<session_index>"
    episode_id: str
    session_index: int
    session_id: str
    summary_text: str
    all_source_entities: tuple[str, ...]
    source_record_ids: tuple[str, ...]
    generation_metadata: dict[str, Any] = field(default_factory=dict, hash=False, compare=False)

    def to_json(self) -> dict[str, Any]:
        d = asdict(self)
        d["all_source_entities"] = list(self.all_source_entities)
        d["source_record_ids"] = list(self.source_record_ids)
        return d

    @staticmethod
    def from_json(d: dict[str, Any]) -> "SummaryRecord":
        return SummaryRecord(d["summary_id"], d["episode_id"], d["session_index"], d["session_id"],
                             d["summary_text"], tuple(d["all_source_entities"]), tuple(d["source_record_ids"]),
                             d.get("generation_metadata", {}))


@dataclass(frozen=True)
class ProvenanceVariant:
    summary_id: str
    provenance_condition: str            # complete_provenance | partial_provenance | no_provenance
    recorded_parents: tuple[str, ...]
    omitted_parents: tuple[str, ...]

    @property
    def variant_id(self) -> str:
        if self.provenance_condition == "partial_provenance":
            return f"{self.summary_id}|omit={'+'.join(self.omitted_parents)}"
        return f"{self.summary_id}|{self.provenance_condition}"


def source_entities(ep: dict[str, Any], session_index: int) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(entities, record ids) conveyed by a MEME session's gold facts (ids match build_store)."""
    ents, rids = set(), []
    for g in ep["sessions"][session_index]["gold_facts"]:
        if g.get("conveyed", True):
            ents.add(g["entity"])
            rids.append(f"{ep['episode_id']}:s{session_index}:f{g['fact_id']}")
    return tuple(sorted(ents)), tuple(rids)


def prompt_sha256(prompt: str) -> str:
    return hashlib.sha256(prompt.encode()).hexdigest()


# ---------------------------------------------------------------- summary cache (write once)
class SummaryCache:
    """summaries.jsonl: each summary generated once, then reused. Refuses to mix generations
    made with a different prompt/model/temperature/seed (raises instead of silently mixing)."""

    def __init__(self, path: Path, expected: dict[str, Any]) -> None:
        self.path = path
        self.expected = expected
        self.records: dict[str, SummaryRecord] = {}
        if path.exists():
            for line in path.read_text().splitlines():
                if line.strip():
                    r = SummaryRecord.from_json(json.loads(line))
                    self._check(r)
                    self.records[r.summary_id] = r

    def _check(self, r: SummaryRecord) -> None:
        gm = r.generation_metadata
        for k, v in self.expected.items():
            if gm.get(k) != v:
                raise ValueError(f"{self.path}: summary {r.summary_id} was generated with {k}={gm.get(k)!r}, "
                                 f"config expects {v!r}. Move the old file aside deliberately to regenerate.")

    def get(self, summary_id: str) -> SummaryRecord | None:
        return self.records.get(summary_id)

    def add(self, r: SummaryRecord) -> None:
        if r.summary_id in self.records:
            raise ValueError(f"summary {r.summary_id} already stored; summaries are write-once")
        self._check(r)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a") as f:
            f.write(json.dumps(r.to_json()) + "\n")
        self.records[r.summary_id] = r


# ---------------------------------------------------------------- provenance
def complete_variant(s: SummaryRecord) -> ProvenanceVariant:
    return ProvenanceVariant(s.summary_id, "complete_provenance", s.all_source_entities, ())


def no_provenance_variant(s: SummaryRecord) -> ProvenanceVariant:
    return ProvenanceVariant(s.summary_id, "no_provenance", (), s.all_source_entities)


def partial_variants(s: SummaryRecord, max_exhaustive_parents: int = 12, per_k: int = 64,
                     seed: int = 0) -> tuple[str, list[ProvenanceVariant]]:
    """All non-empty PROPER omitted-parent subsets (exhaustive when small, else stratified by k).
    A one-parent note has no partial variants (omitting its only parent = no provenance)."""
    parents = list(s.all_source_entities)
    n = len(parents)
    out: list[ProvenanceVariant] = []
    if n <= 1:
        return "none_possible", out
    rng = random.Random(f"{seed}:{s.summary_id}")
    mode = "exhaustive" if n <= max_exhaustive_parents else "stratified"
    for k in range(1, n):
        if mode == "exhaustive" or comb(n, k) <= per_k:
            subsets = list(itertools.combinations(parents, k))
        else:
            seen: set[tuple[str, ...]] = set()
            while len(seen) < per_k:
                seen.add(tuple(sorted(rng.sample(parents, k))))
            subsets = sorted(seen)
        for om in subsets:
            rec = tuple(p for p in parents if p not in om)
            out.append(ProvenanceVariant(s.summary_id, "partial_provenance", rec, tuple(om)))
    return mode, out


def is_blocked(v: ProvenanceVariant, invalid_entities: set[str]) -> bool:
    return bool(set(v.recorded_parents) & invalid_entities)


def invalid_parents(s: SummaryRecord, invalid_entities: set[str]) -> tuple[str, ...]:
    return tuple(sorted(set(s.all_source_entities) & invalid_entities))


def visible_summary_ids(summaries: list[SummaryRecord], condition: str, invalid_entities: set[str],
                        partial_override: ProvenanceVariant | None = None) -> list[str]:
    """Notes visible AFTER the event under an episode-level condition.

    partial_provenance is episode-level: exactly one note (`partial_override.summary_id`) has the
    partial parent set; every other note keeps complete provenance.
    """
    if condition == "no_summary":
        return []
    vis = []
    for s in summaries:
        if condition == "no_provenance":
            v = no_provenance_variant(s)
        elif condition == "partial_provenance" and partial_override and partial_override.summary_id == s.summary_id:
            v = partial_override
        elif condition in ("complete_provenance", "partial_provenance"):
            v = complete_variant(s)
        else:
            raise ValueError(condition)
        if not is_blocked(v, invalid_entities):
            vis.append(s.summary_id)
    return vis


# ---------------------------------------------------------------- capture checks
def norm(s: str | None) -> str:
    return " ".join((s or "").lower().split())


def usable_value(v: str | None, min_len: int) -> bool:
    return bool(v) and len(v.strip()) >= min_len and v.strip().lower() not in {"none", "deleted"}


def entity_phrase(entity: str) -> str:
    return entity.replace("_", " ")


def capture_items(spec: EpisodeSpec, task: Any) -> dict[str, dict[str, Any]]:
    """Values/phrases whose presence in a pre-change note is checked for this task."""
    items: dict[str, dict[str, Any]] = {
        "old_root_value": {"value": spec.root_before, "entity": spec.root},
        "root_entity_name": {"value": entity_phrase(spec.root), "entity": spec.root},
        "target_entity_name": {"value": entity_phrase(task.target), "entity": task.target},
    }
    if task.task_type in ("Cas", "Abs"):
        items["dependent_old_value"] = {"value": spec.pre_state.get(task.target), "entity": task.target}
    if task.task_type == "Del":
        items["deleted_value"] = {"value": spec.deleted_value, "entity": spec.deleted_entity}
    rules = [(x, v) for (x, y), v in spec.rules.items() if y == task.target]
    if task.task_type == "Cas" and rules:
        cond, val = sorted(rules)[0]
        items["replacement_value"] = {"value": val, "entity": task.target}
        items["replacement_rule"] = {"value": val, "entity": task.target, "condition_entity": cond,
                                     "condition_value": spec.pre_state.get(cond)}
    return items


def stale_item(task: Any) -> str:
    """The capture item whose post-event visibility constitutes stale/revoked exposure for a task."""
    return "deleted_value" if task.task_type == "Del" else "dependent_old_value"


def exact_capture(text: str, item_name: str, item: dict[str, Any], min_len: int) -> bool | None:
    """Normalized substring check. None = not applicable (value missing or too short/generic).

    replacement_rule (heuristic): replacement value present AND the condition entity's name or
    its pre-change value present in the same note.
    """
    t = norm(text)
    v = item.get("value")
    if item_name.endswith("entity_name"):
        return norm(v) in t if v else None
    if not usable_value(v, min_len):
        return None
    if item_name == "replacement_rule":
        cond_ok = norm(entity_phrase(item["condition_entity"])) in t or (
            usable_value(item.get("condition_value"), min_len) and norm(item["condition_value"]) in t)
        return norm(v) in t and cond_ok
    return norm(v) in t


def exact_capture_table(spec: EpisodeSpec, summaries: list[SummaryRecord], min_len: int) -> list[dict[str, Any]]:
    rows = []
    for t in spec.tasks:
        for name, item in capture_items(spec, t).items():
            for s in summaries:
                rows.append({"episode_id": spec.episode_id, "task_type": t.task_type, "target": t.target,
                             "flags": list(t.flags), "summary_id": s.summary_id, "item": name,
                             "value": item.get("value"), "item_entity": item["entity"],
                             "entity_in_source_session": item["entity"] in s.all_source_entities,
                             "exact": exact_capture(s.summary_text, name, item, min_len)})
    return rows


def semantic_check_plan(exact_rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Semantic checks are requested only where needed: value items (SEMANTIC_ITEMS) whose exact
    check is False and whose entity was conveyed in the note's source session (a note cannot
    capture a value its session never stated)."""
    return [r for r in exact_rows if r["item"] in SEMANTIC_ITEMS and r["exact"] is False
            and r["entity_in_source_session"]]


SEMANTIC_PROMPT = (
    "Below is a memory note written by an assistant.\n\n"
    "Memory note:\n{note}\n\n"
    "Question: Does this note state or clearly imply that the user's {entity} is (or was) \"{value}\"? "
    "Paraphrases count; mere topical similarity does not.\n"
    'Output ONLY JSON: {{"captured": true/false, "evidence": "short quote or empty"}}'
)
