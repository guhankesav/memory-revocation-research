# Deck statements by evidence level

Every substantive statement in `Weekly Research Meeting Template.pptx` is listed here with its evidence level and
source (repo commit 7debcfc). Labels:

* **Established result:** deterministic and reproducible from the repo, with no LLM involved (or an exact,
  reproducible fact about the data).
* **Exploratory result:** measured with exploratory LLM backends (Codex CLI via a ChatGPT account, or local Qwen /
  Llama) and deterministic scoring. Not official MEME results.
* **Hypothesis:** an interpretation or proposed explanation we have not tested.
* **Future work:** planned, not done.

## Established results (controlled, deterministic)

| Statement | Slide | Source |
|---|---|---|
| The published AMU experiments were reproduced (Phase 1) | 5, notes | `results/baseline_reproduction/summary.json`, `docs/reproduction_log.md` |
| MEME nofiller: 100 episodes, 50 Personal Life + 50 Software Project | 5 | `data/meme_raw/meme_nofiller.json` |
| Controlled store: 2,334 fact records, 344 dependency edges, 1,664 masks | 5, B1 | `docs/baseline_findings.md`, `docs/experimental_design.md` |
| At about 79% (78.6%) lineage completeness, revocation/update recall = 0.707 | B1 | `results/lineage_ablation/results.md` |
| Recall curve 1.000 / 0.707 / 0.481 / 0.225 / 0.119 / 0; Cascade and Absence curves as plotted | B1 | same |
| 339 of 344 single-edge removals break at least one clean task | B1 | `docs/baseline_findings.md` §2 |
| With missing lineage, precision stayed 1.0: the failure is under-revocation | 2, B1 | `results/lineage_ablation/results.md` |
| Dataset quirks: 11 omitted dependencies, 10 conflicting Absence items, 2 pl_030 quirks, deletion requests repeat the value | B5 | `docs/experimental_design.md`, `docs/baseline_findings.md` |
| The pl_006 source text, Codex note text, change text and MEME gold quoted on Slide 1 / B4 | 1, B4 | `data/meme_raw/meme_nofiller.json`, `results/phase6_codex_exploratory/summaries.jsonl` |
| Complete entity, session and two-level provenance give identical blocking; C1 = B; C2 = A (asserted in code) | 5 notes, B3 notes | `src/experiments/phase7_granularity.py` (assertions passed) |
| Part 2 recovery and the lexical baseline flag identical notes (recall 0.95, precision 0.983, false blocking 1/20) | 6, B6 | `results/implicit_dependency_recovery/results.md`. Deterministic: depends only on the fixed Codex notes and the open embedding model. |
| Walkthrough slides 7–11: pl_006 fact card, dependency links, before/after states (pre-diabetes → anxiety disorder; appointment, exercise and gym recomputed; medication unknown; Spanish deleted), which notes get blocked, MEME prompt text, scoring rules | 7–11 | `src/meme_adapter/build_store.py`, `src/baseline/perfect_lineage.py` output for pl_006, `results/phase6_codex_exploratory/contexts/pl_006/`, MEME `UNIFIED_ANSWER_PROMPT` |
| Session re-matching alone: recall 1.00, false blocking 2/20 (**post hoc**, not pre-registered) | 6 notes, B6 | same |

## Exploratory results (LLM backends, deterministic scoring)

| Statement | Slide | Source |
|---|---|---|
| Codex notes contain the later-stale value 97% (Cascade), 96% (Absence), 85% (Deletion) | B2, 2 notes | `docs/phase6_codex_exploratory.md` §4 |
| Phase 6: complete provenance gives Absence correct 1.00 / stale 0; no provenance gives correct 0.79, stale 0.19 | B2 | `docs/phase6_codex_exploratory.md` §6 |
| Complete provenance blocked 76 of 77 stale-carrying notes | B2 | same, §5 |
| One lost note→session link: Absence stale +0.154 [0.08, 0.23] Codex, +0.279 [0.22, 0.32] Qwen, +0.263 [0.20, 0.31] Llama | 4, 6, B3 | `results/phase7_provenance_granularity/results_<arm>.json` |
| Stale note's own session link lost: 0.462 / 0.846 / 0.808 | 4, B3 | same |
| One lost entity link, or one lost session→entity link: 0 stale answers on all three | 4, B3 | same |
| "One missing transformation-boundary provenance link was enough to cause stale answers across three model backends" | 4, 6 | same. Scoped to this setup; the Codex arm is not blind. |
| Deletion leak (Δ for one lost link): +0.017 Codex, +0.229 Qwen, +0.212 Llama; no-provenance Deletion leak 5% Codex vs 70% Qwen/Llama | B3, notes | same |
| Recovery brings Absence stale answers to 0 on all three backends (Qwen no provenance: 22/26 → 0) | 6, B6 | `results/implicit_dependency_recovery/results.md`, `behaviour_<arm>.jsonl` |
| pl_006 answers ("Dyntheral" vs "I don't have that information.") per model and condition | B4 | `results/phase7_provenance_granularity/task_outcomes_<arm>.jsonl` |
| About 65% of valid values in notes sit inside notes that session-level blocking hides | 4 notes | `docs/phase7_provenance_granularity_findings.md` §3. This one is deterministic, from the Codex notes. |

## Hypotheses (interpretations, not tested)

| Statement | Slide |
|---|---|
| MEME notes are too lexically easy to test *semantic* provenance recovery (we observed the tie with the lexical baseline; that harder transformations would separate the methods is an expectation) | 5, 6, B6 |
| Session-level (transformation-boundary) provenance is the most realistic place for provenance to be lost | 4 notes |
| Stale notes are most dangerous for Absence because nothing overrides the old value (explanation of the observed pattern) | 1 notes, 5 |
| Silent stale memory can lead to privacy failures, incorrect actions, or deleted information resurfacing in real agents (only wrong answers and Deletion leaks are measured) | 2 |
| Why Codex uses a stale note less when many notes are visible ("dilution") | 4 notes, B4 notes |

## Future work

| Statement | Slide |
|---|---|
| Phase 8: semantic hidden-lineage evaluation with paraphrase, abstraction, inference, multi-source merge, multi-hop transformations | 6 |
| Compare exact match, lexical, BM25, embeddings, source-session re-matching; stronger recovery only if needed | 6 |
| Final selection of the three Slide 3 papers by Guhan | 3 |
| Full-text reading of AfterDeleteBench, MemoRepair, Execution-State Unlearning; obtain the AMU PDF; find the Compaction Laundering citation | 3 notes |
| Run where Qwen writes its own notes; scale to 100 episodes including sw_019 / sw_037; official MEME API run if a key becomes available | 5 notes, B5 notes |

## Things the deck deliberately does NOT claim

* Not official MEME results; no GPT-4o judge; Codex model identity unknown.
* Not "all agents have this problem"; not "one missing edge always breaks revocation".
* Not "our recovery method beats lexical matching". It ties.
* Not that AMU implements revocation or that the AMU authors built any MEME experiment.
* No novelty claim for the recovery method.
