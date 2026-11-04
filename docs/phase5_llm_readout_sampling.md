# Pre-registration: Phase 5 LLM read-out sampling rule

**Status:** registered on 2026-11-03, BEFORE any LLM answer for this experiment exists.
The rule is implemented in `src/experiments/phase5_readout.py` (`population`, `sample`) with
parameters in `configs/phase5_readout.yaml`. The resulting manifest is generated with
`--make-manifest` (no API call) and committed. Its sha256 is recorded at the bottom of this file.
The code refuses to overwrite an existing manifest.

## Question

Does the state-level degradation measured in Phase 5 (stale dependent state under incomplete
semantic lineage) translate into degraded answers when an LLM reads the maintained store?

## Population

All edge masks of the Phase 5 primary variant (`recorded_only`). For every one of the 100 MEME nofiller
episodes, that is every subset of the episode's relevant ground-truth dependency edges (1,664 masks).
Each mask defines one maintained fact store (complete-lineage events applied, maintenance using
only the recorded edges). Phase 5 numbers are only recomputed, never changed.

## Strata

* **Lineage level** (realized completeness c of the mask):
  `L100` c = 1 · `L75` 0.75 ≤ c < 1 · `L50` 0.5 ≤ c < 0.75 · `L25` 0.25 ≤ c < 0.5 · `L0` c = 0.
  Masks with 0 < c < 0.25 are **not** sampled.
* **Domain**: Personal Life vs Software Project.
* **Removal type** (L75/L50/L25 only): `intermediate` if at least one missing edge points into a node that has
  children in the ground-truth graph; otherwise `leaf`. L100 and L0 have no removal type.
* Cells: 2 domains × {L100, L0} + 2 domains × {L75, L50, L25} × {intermediate, leaf} = **16 cells**.

## Draw (deterministic)

`random.Random(20261103)`. Cells are processed in sorted order (domain, level, removal type). In each cell:
1. Sort the eligible episodes (those with ≥ 1 mask in the cell) by id, shuffle with the RNG, and take the first **6**.
   A cell with fewer than 6 eligible episodes takes all of them, and the shortfall is recorded in the manifest.
2. For each chosen episode, sort its eligible masks by their missing-edge string and pick **one** with `rng.choice`.

At most one mask per episode per cell. An episode may appear in several cells.

## Task types

Every sampled store is queried with **all** of its episode's Cascade, Absence, and Deletion after-questions,
so the three types are balanced by construction (each episode has 1–2 Cas, 1–2 Abs, and 1 Del).
Before-questions are answered once per episode on the pre-event store, for MEME's trivial-pass filter.
Flagged dataset-quirk tasks (`abs_target_has_rule`, `cas_gold_equals_before`, `target_never_stated`) are
answered but excluded from primary analysis and reported separately.

## Measurement

* Answer: MEME `UNIFIED_ANSWER_PROMPT`, gpt-4.1-mini, temperature 0, max_tokens 500 (MEME settings).
* Scoring: MEME `judge_episode` (gpt-4o, task-specific prompts, trivial-pass filter); primary = real pass.
* State-level correctness of each sampled task is computed deterministically and stored in the manifest
  before any answer exists.

## Analysis plan (fixed now)

Per level × task type:
* LLM accuracy;
* state-level accuracy;
* agreement rate;
* count of **LLM recovers despite stale state** (state wrong, LLM correct);
* count of **LLM fails despite correct state**.

Secondary: the same by removal type (intermediate vs leaf) and by domain. No samples are added, removed,
or re-drawn after answers are seen. Any deviation will be reported as a deviation.

## Manifest record

* `results/phase5_llm_readout/manifest.json` sha256 `1b00e0caa5abd2c499788ac945a1e8728c8781140a73d0d048e92dffed0681c0`
* 96 samples, 59 distinct episodes, 16 cells × 6, no shortfall; tasks: Cas 180, Abs 137, Del 96
  (flagged tasks included, excluded from primary analysis)
* Planned calls (no answers exist yet): {"answer": 662, "judge_upper_bound": 662, "note": "before-questions are answered once per episode (identical pre-event store); identical judge prompts are cached"}
* Generated with: `.venv/bin/python -m src.experiments.phase5_readout --make-manifest` (no API call)
