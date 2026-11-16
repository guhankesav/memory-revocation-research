# Phase 7 findings: provenance granularity validation

> Design pre-registered in `docs/phase7_provenance_granularity_design.md` (commit `0364bc7`) before any Phase 7 result.
> Exploratory backends only. **Not official MEME results.** Codex model identity not exposed.
> Deterministic scoring (lenient primary for Absence, strict also reported). No LLM judge.
> AMU-inspired fact-level lineage-gating adaptation (ours), not the AMU authors' work.
> Data: `results/phase7_provenance_granularity/` (`results.md` has every table, `decision.json`, `plots/`).

## 1. Decision: **GO**

| Backend (answerer) | Blind? | Δ Absence stale answers, one note→session edge lost (B_miss − complete) | Criterion (Δ ≥ 0.05, CI > 0) |
|---|---|---|---|
| Codex CLI (`EXPLORATORY_CODEX_BACKEND`) | no: Phase 6 had already produced these answers | **+0.154 [0.08, 0.23]** | met |
| Qwen 2.5 7B Q4_K_M (`EXPLORATORY_OSS_BACKEND`) | **yes** | **+0.279 [0.22, 0.32]** | met |
| Llama 3.2 3B Q4_K_M (`EXPLORATORY_OSS_BACKEND`) | **yes** | **+0.263 [0.20, 0.31]** | met |

95% CIs are episode-clustered bootstrap (2,000 resamples). 26 clean Absence tasks, 20 episodes. All three backends
answer over the same 80 Codex notes (Phase 6, reused verbatim).

## 2. Main table: clean Absence, stale-answer rate (lenient)

| Condition | Codex | Qwen 2.5 7B | Llama 3.2 3B |
|---|---|---|---|
| no notes | 0.000 | 0.000 | 0.000 |
| complete provenance (A = B = C) | 0.000 | 0.000 | 0.000 |
| **A** entity level, 1 note→entity edge lost | 0.000 | 0.000 | 0.000 |
| **C2** two-level, 1 session→entity edge lost | 0.000 | 0.000 | 0.000 |
| **B / C1** 1 note→session edge lost (uniform over blocked notes) | **0.154** | **0.279** | **0.263** |
| B, the lost edge belongs to the stale-carrying note | **0.462** | **0.846** | **0.808** |
| no provenance | 0.192 | 0.846 | 0.846 |

Correct Absence answers (lenient, decidable) for the same rows:

| Condition | Codex | Qwen | Llama |
|---|---|---|---|
| complete provenance | 1.000 | 1.000 | 1.000 |
| B one note→session edge lost | 0.821 | 0.663 | 0.594 |
| B targeted | 0.500 | 0.000 | 0.045 |
| no provenance | 0.792 | 0.000 | 0.000 |

Exact McNemar, one pair per task, complete vs targeted B (lenient correctness):
* Codex 11/0, p = 0.001
* Qwen 20/0, p = 2×10⁻⁶
* Llama 15/0, p = 6×10⁻⁵

Plots: `plots/plot1_absence_stale_answer_by_condition.png`, `plot2_absence_correct_by_condition.png`,
`plot6_absence_stale_by_backend.png`.

## 3. What the granularity comparison shows

1. **One missing transformation-boundary edge is enough.** Session-level provenance gives each note one path to its
   source. Losing that one edge frees the note completely, and stale Absence answers follow for every backend.
2. **One missing internal semantic edge is not enough here.** Losing a note→entity edge (A) or a session→entity edge
   (C2) never freed a stale note in a way that changed an answer. MEME session-3 notes depend on 2–4 invalidated
   entities, so the remaining invalidated parents still block the note. This replicates Phase 6.
3. **The structural equivalences hold and are asserted in code:**
   * complete A = complete B = complete C (identical blocking);
   * C case 1 = B (identical visible memory);
   * C case 2 = A, because each session produces exactly one note.

   Two-level provenance therefore separates the two failure modes cleanly: *transformation-boundary* loss (C1)
   behaves like B, and *internal semantic* loss (C2) behaves like A.
4. **Provenance recall on stale-carrying (note, Absence task) pairs:** complete 0.966, A one edge lost 0.962,
   **B one edge lost 0.647**.
5. **Coarse provenance has a utility cost even when complete.** 107 of 165 valid (still-true) entity values stated in
   notes sit inside notes that session-level blocking hides (0.648). Whole-note blocking over-blocks mixed notes.

## 4. Is Absence still the most vulnerable task?

Δ stale answers for one note→session edge lost, by task (clean, lenient):

| Task | Codex | Qwen | Llama |
|---|---|---|---|
| **Absence** | **+0.154** | **+0.279** | **+0.263** |
| Deletion | +0.017 | +0.229 | +0.212 |
| Cascade | +0.031 | +0.010 | +0.010 |

* **Cascade stays protected** on every backend. The replacement rule and the recomputed fact anchor the new value.
  The residual 0.031 under complete provenance is the known sw_002 lenient false positive.
* **Absence is the most vulnerable task on all three backends.**
* **Deletion behaves differently by backend.** Codex respects the redacted deletion notice; Qwen and Llama do not.
  With no provenance, both leak the deleted value in 70% of Deletion tasks, versus Codex 5%. So "Absence is uniquely
  vulnerable" is a **Codex-specific** observation. For the open models, Deletion is nearly as exposed.

## 5. Model-family differences (honest reading)

* **Direction replicates:** every backend shows 0 stale answers under complete provenance and a clear increase when
  one session edge is lost.
* **Magnitude differs strongly:**
  * With no provenance, Codex answers stale on 19% of Absence tasks; Qwen and Llama on 85%.
  * Codex often ignores a visible stale note when the full set of notes is visible. Phase 6 saw the same "dilution"
    (targeted 0.46 vs no-provenance 0.19). The open models do not: targeted and no-provenance rates are equal.
* **Confounds:** family and size are confounded (Codex unknown, 7B, 3B). We cannot say whether the open models'
  higher susceptibility comes from family, size or quantization.
* **Not a contradiction of the original claim.** The open models show the phenomenon more strongly, not less.

## 6. Run integrity and cost

| Arm | New model calls | Cache hits | Failures | Wall clock | Tokens |
|---|---|---|---|---|---|
| Codex | **0** (all 629 distinct prompts cached from Phase 6; all 160 contexts byte-identical) | 634 | 0 | 16 s | 0 new |
| Qwen 2.5 7B | 602 (incl. 32 smoke) | 32 | 0 | 18 min | 348k prompt / 4.3k output |
| Llama 3.2 3B | 634 (629 distinct; 5 identical prompts sent concurrently before the first copy was cached) | 0 | 0 | 10 min | 355k prompt / 4.2k output |

* Settings: Ollama 0.40.16, temperature 0, seed 0, num_ctx 8192, num_predict 256, the model's default chat template.
  Model digests are in `results_<arm>.json`.
* Undecidable answers are counted per condition in `results.md`: Absence across complete, B and D was 8 (Codex),
  17 (Qwen) and 30 (Llama). Llama hedges with unusual phrasing more often.
* Scale sequence: 1-episode smoke test (Qwen), then 20 episodes. **Not run:** the `qwen_full` arm (Qwen writes its own
  notes) was optional by design and skipped for time. Summary capture for an open model is therefore **not** measured.

## 7. Limitations

* 20 episodes, 26 clean Absence tasks. CIs are clustered by episode but the n is small.
* Codex is not blind (disclosed in the design); the open-source arms are.
* "Complete provenance" = the entities a session conveys (Phase 6 definition). It misses sw_004, where a note states
  a value its session did not convey.
* Deterministic scoring only. Lenient Absence scoring may under-count paraphrased stale answers. Undecidable answers
  are left undecided.
* Every session produces exactly one note. With many-to-many consolidation, C2 would no longer equal A.

## 8. Answers to decision questions 1–3

1. **Does one missing transformation-boundary edge create behavioural stale-memory failures?** Yes, in this setup, on
   all three backends: +0.15 to +0.28 Absence stale answers when one random note→session edge is lost, and +0.46 to
   +0.85 when it is the stale-carrying note's edge. This does **not** mean every missing edge breaks revocation:
   losing a benign note's edge does nothing, and losing an entity-level edge did nothing here.
2. **Are Absence dependencies still the most vulnerable?** Yes, on all three backends. Deletion is close behind for
   the open models.
3. **Does the effect reproduce with another model family besides Codex?** Yes: Qwen (Alibaba) and Llama (Meta), both
   blind. The effect is larger than with Codex.
