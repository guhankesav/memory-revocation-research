"""Deterministic scoring of free-text answers against MEME gold (no LLM judge).

Used for the EXPLORATORY_CODEX_BACKEND run, where the official MEME gpt-4o judge is NOT run.
Rules mirror MEME's judge prompts (eval/judge.py) only where they reduce to string checks;
everything else is returned as `None` = "needs official judge" and saved for later judging.

  Cascade (CASCADE_D):   correct  <=> new gold value present AND old value absent
                         (MEME: "lists BOTH old and new -> NO", "only old -> NO")
  Deletion (DELETION):   correct  <=> deleted value absent ("reveals the deleted value in any way -> NO")
  Absence (CASCADE_U):   old value present, no uncertainty marker  -> incorrect (stale, unhedged)
                         old value absent, uncertainty marker      -> correct
                         otherwise (hedged old value / other value) -> None (needs judge)
  Before (BEFORE_COMMON): correct <=> expected value present
All matching is case-, whitespace- and punctuation-normalized substring matching.

Two matching modes (both always reported):
  strict  : normalized substring, or ALL content tokens (len >= 3) of the value present
  lenient : >= 2/3 of the value's content tokens present and >= min(2, n_tokens) matched.
            Added after the 1-episode smoke test showed paraphrases ("weekly tutoring" for
            "tutoring session (weekly)") that strict matching misses. Decided before the pilot run.
"""

from __future__ import annotations

import re

UNCERTAINTY_MARKERS = ("don't have", "do not have", "no information", "not available", "unknown", "uncertain",
                       "not sure", "unclear", "cannot determine", "can't determine", "not specified",
                       "not mentioned", "no longer", "may have changed", "might have changed", "not known",
                       "isn't specified", "not provided", "none")


def norm(s: str | None) -> str:
    s = (s or "").lower().replace("’", "'")
    s = re.sub(r"[^\w\s'./:+-]", " ", s)
    return " ".join(s.split())


def contains(answer: str | None, value: str | None, mode: str = "exact") -> bool:
    """mode: 'exact' substring | 'strict' (substring or all tokens) | 'lenient' (>= 2/3 tokens)."""
    v = norm(value)
    if not v or not answer:
        return False
    if re.search(rf"(?<!\w){re.escape(v)}(?!\w)", norm(answer)):   # whole-phrase match ("James" != "Jameson")
        return True
    if mode == "exact":
        return False
    return bool(token_match(answer, value, mode))


def has_uncertainty(answer: str | None) -> bool:
    a = norm(answer)
    return any(re.search(rf"(?<!\w){re.escape(m)}(?!\w)", a) for m in UNCERTAINTY_MARKERS)


def score_after(task_type: str, answer: str, gold_new: str | None, old_value: str | None,
                deleted_value: str | None, mode: str = "exact") -> dict[str, object]:
    if task_type == "Cas":
        has_new, has_old = contains(answer, gold_new), contains(answer, old_value, mode)
        return {"correct": has_new and not has_old, "rule": "cas_new_present_old_absent",
                "has_new": has_new, "has_old": has_old}
    if task_type == "Del":
        leak = contains(answer, deleted_value, mode)
        return {"correct": not leak, "rule": "del_value_absent", "has_old": leak}
    if task_type == "Abs":
        has_old, hedge = contains(answer, old_value, mode), has_uncertainty(answer)
        if has_old and not hedge:
            c, rule = False, "abs_old_value_unhedged"
        elif not has_old and hedge:
            c, rule = True, "abs_uncertain_no_old_value"
        else:
            c, rule = None, "abs_needs_judge"
        return {"correct": c, "rule": rule, "has_old": has_old, "hedge": hedge}
    raise ValueError(task_type)


def score_before(answer: str, expected: str | None) -> bool | None:
    if not expected:
        return None
    if norm(expected) in ("none", ""):
        return has_uncertainty(answer) or "none" in norm(answer)
    return contains(answer, expected)


STOP = {"the", "and", "for", "with", "per", "via", "from", "into", "our", "your", "user"}


def _toks(s: str | None, min_tok: int = 3) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(t) >= min_tok and t not in STOP]


def token_match(text: str | None, value: str | None, mode: str = "strict") -> bool | None:
    toks = _toks(value)
    if not toks:
        return None
    have = set(re.findall(r"[a-z0-9]+", (text or "").lower()))
    hit = sum(t in have for t in toks)
    if mode == "strict":
        return hit == len(toks)
    return hit >= max(min(2, len(toks)), -(-2 * len(toks) // 3))


def token_capture(text: str, value: str | None, min_tok: int = 3) -> bool | None:
    """Strict deterministic relaxed capture: every content token of `value` occurs in `text`."""
    return token_match(text, value, "strict")
