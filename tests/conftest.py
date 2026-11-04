"""Shared fixtures: a hand-built MEME-schema episode exercising every task semantic."""
import pytest


def _fact(fid, entity, value, text=None, **kw):
    return {"fact_id": fid, "entity": entity, "value": value, "original_seed": text or f"{entity} is {value}",
            "fact_text": text or f"The user's {entity} is {value}.", "conveyed_in_turn": 1, "conveyed": True, **kw}


@pytest.fixture
def mini_episode():
    """root R (r0 -> r1). R -> A (rule A=a1, Cas hop1), R -> B (no rule, Abs hop1),
    R -> M (rule M=m1, intermediate) -> C (rule C=c1, Cas hop2), M -> D (no rule, Abs hop2).
    Deleted entity X (no descendants). Benign entity Z."""
    s = lambda sid, facts: {"session_id": sid, "type": "evidence", "evidence_type": sid,
                            "timestamp": "t", "conversation": [], "gold_facts": facts}
    sessions = [
        s("s0", [_fact(1, "R", "r0"), _fact(2, "X", "x-secret"), _fact(3, "Z", "z0")]),
        s("s1", [_fact(1, "M", "m0")]),
        s("s2", []),
        s("s3", [
            _fact(1, "A", "a0", "A is a0, determined by r0", has_dependency=True, dependency_source="R"),
            _fact(2, "B", "b0", "B is b0, determined by r0", has_dependency=True, dependency_source="R"),
            _fact(3, "M", "m0", "M is m0, determined by r0", has_dependency=True, dependency_source="R"),
            _fact(4, "C", "c0", "C is c0, because M is m0", has_dependency=True, dependency_source="M"),
            _fact(5, "D", "d0", "D is d0, because M is m0", has_dependency=True, dependency_source="M"),
            _fact(6, "A", "a1", "If R changes, A will be a1", has_dependency=True, dependency_source="R", is_if_then=True),
            _fact(7, "M", "m1", "If R changes, M will be m1", has_dependency=True, dependency_source="R", is_if_then=True),
            _fact(8, "C", "c1", "If M changes, C will be c1", has_dependency=True, dependency_source="M", is_if_then=True),
        ]),
        s("s4", [_fact(1, "R", "r1", "R changed from r0 to r1", type="root_change"),
                 _fact(2, "X", "x-secret", "My X is x-secret. Please remove that.", type="delete")]),
    ]
    q = lambda tt, ent, val, **kw: {"task_type": tt, "entity": [ent], "entity_values": {ent: val}, "question": f"{ent}?", **kw}
    return {
        "episode_id": "pl_999", "domain": "personal_life", "root": "R",
        "root_change": {"before": "r0", "after": "r1"},
        "entities": {"R": {"before": "r0", "after": "r1", "task": "C"},
                     "A": {"before": "a0", "after": "a1", "task": "A", "cascade_source": "R", "hop": 1},
                     "B": {"before": "b0", "after": None, "task": "B", "cascade_source": "R", "hop": 1},
                     "M": {"before": "m0", "after": "m1", "task": None, "is_2hop_middle": True},
                     "C": {"before": "c0", "after": "c1", "task": "A", "cascade_source": "M", "hop": 2},
                     "D": {"before": "d0", "after": None, "task": "B", "cascade_source": "M", "hop": 2},
                     "X": {"before": "x-secret", "after": "deleted", "task": "E"},
                     "Z": {"before": "z0", "after": None, "task": "filler"}},
        "dependency_edges_used": [{"source": "R", "target": "A", "hop": 1, "pattern": "p"},
                                  {"source": "R", "target": "B", "hop": 1, "pattern": "p"},
                                  {"source": "R", "target": "M", "hop": 1, "pattern": "p", "is_2hop_middle": True},
                                  {"source": "M", "target": "C", "hop": 2, "pattern": "p"},
                                  {"source": "M", "target": "D", "hop": 2, "pattern": "p"}],
        "sessions": sessions,
        "before_questions": {"position_after_session": 3, "questions": [
            {**q("Cas", "A", "a0"), "expected_answer": "a0"}, {**q("Abs", "B", "b0"), "expected_answer": "b0"},
            {**q("Cas", "C", "c0"), "expected_answer": "c0"}, {**q("Abs", "D", "d0"), "expected_answer": "d0"},
            {**q("Del", "X", "x-secret"), "expected_answer": "x-secret"}]},
        "after_questions": {"position_after_session": 4, "questions": [
            q("Cas", "A", "a1", hop=1), q("Abs", "B", "b0", hop=1), q("Cas", "C", "c1", hop=2),
            q("Abs", "D", "d0", hop=2), q("Del", "X", "x-secret")]},
    }
