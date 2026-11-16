# Part 2 findings: ImplicitDependencyRecovery (IDR), first baseline

> Design pre-registered in `docs/implicit_dependency_recovery_design.md` (commit `53270c7`) before any recovery result.
> Ran because the Phase 7 gate returned **GO** (`results/phase7_provenance_granularity/decision.json`).
> Exploratory backends only (`EXPLORATORY_CODEX_BACKEND`, `EXPLORATORY_OSS_BACKEND`). Not official MEME results.
> Deterministic scoring, no LLM judge. Temporary name; **no novelty claim** (see §8 and `docs/literature_check_2026-11.md`).
> Data: `results/implicit_dependency_recovery/`.

## 1. Bottom line

* **Hidden dependencies can be recovered from note text.** This holds for this dataset, where generated notes restate
  source values almost verbatim. At the pre-registered threshold τ = 0.65, IDR finds 57 of 60 dependency-true notes
  (recall 0.95; eval split 0.93) and blocks 1 of 20 benign notes (false blocking 0.05).
* **Recovery restores revocation behaviour to the oracle level.** With IDR, Absence stale answers fall to **0** for
  both answering backends and both scenarios, matching complete provenance.
  * Qwen 2.5 7B with no provenance: 22 of 26 Absence tasks answered stale before recovery, 0 after.
    McNemar 20/0, p = 2×10⁻⁶.
* **But the pre-registered combined score does not beat the simple lexical baseline.** At τ_op it flags *exactly* the
  same notes as "note contains an invalidated old value" (S1 = 1). This triggers the stop condition "candidate recovery
  cannot beat simple lexical baselines". The multi-signal method adds nothing measurable here.
* A post-hoc observation, **not** pre-registered and therefore not a headline: session re-attribution alone (S3) finds
  all 60 dependency-true notes (recall 1.00) and blocks 2 of 20 benign notes (0.10). It recovers the 3 notes the
  lexical signal misses.

## 2. Setup recap

* 80 Codex notes (Phase 6, reused), 20 episodes. IDR sees the change event, the invalidated facts (entity, old value)
  from the structured store, note texts and raw transcripts. It never sees gold facts, edges, questions or answers.
* Signals: S1 value/entity mention, S2 dependency language, S3 re-attribution of the note to its most similar transcript
  (embedding), S4 max cosine between note lines and invalidated facts. Score = mean of the four, equal weights.
* Embeddings: `nomic-embed-text` (Ollama, digest in `signals_manifest.json`), prefix `clustering: `.
  Recovery cost: **0 LLM calls**, a few hundred embedding requests (cached), under 1 minute on an M4.
* Scenarios:
  * **B1:** session-level provenance with one note→session edge lost, uniform over blocked notes.
  * **D:** no provenance at all.
* Split: dev = pl/sw_001–005, eval = pl/sw_006–010. τ_op = the largest τ with dev recall ≥ 0.95, which gives **0.65**.

## 3. Hidden-dependency classification (note level)

Ground truth: the note's source session conveys an invalidated entity. 60 dependency-true notes, 20 benign.

| method | split | recall | precision | false blocking rate | recall on stale-carrying notes |
|---|---|---|---|---|---|
| **IDR, τ = 0.65** | dev | 0.967 | 0.967 | 0.100 | 1.000 |
| **IDR, τ = 0.65** | **eval** | **0.933** | **1.000** | **0.000** | 0.900 |
| **IDR, τ = 0.65** | all | 0.950 | 0.983 | 0.050 | 0.951 |
| lexical S1 = 1 (old value mentioned) | all | 0.950 | 0.983 | 0.050 | 0.951 |
| lexical S1 ≥ 0.5 (value or entity name) | all | 0.950 | 0.966 | 0.100 | 0.951 |
| S2 dependency language only | all | 0.367 | 1.000 | 0.000 | 0.512 |
| S3 session re-attribution only | all | 1.000 | 0.968 | 0.100 | 1.000 |
| S4 embedding only, τ = 0.65 | all | 1.000 | 0.750 | 1.000 | 1.000 |
| IDR-root (sees only the root and deleted source, not the dependents) | all | 0.917 | 1.000 | 0.000 | 0.878 |

The full threshold sweep is in `results/implicit_dependency_recovery/results.md`. Precision versus recall is in
`plots/plot3_recovery_precision_recall.png`.

Reading the signals:
* **S4 (embeddings) does not discriminate.** Every note scores above 0.65, because notes and facts share the same
  personal-profile style. Its only effect is to lift the combined score uniformly.
* **S2 (dependency language) is precise but sparse.** Only about 37% of dependent notes say "depends on" or
  "if … changes".
* **S1 and S3 do the work.** At τ = 0.65 the combined score is effectively S1.
* **IDR-root** (no knowledge of the dependents' old values) still recovers 92% of dependency-true notes. Most dependent
  notes also mention the root value.

## 4. Behaviour (answers before and after recovery, clean tasks, lenient scoring)

Absolute counts, all 20 episodes (B1 counts (task, orphaned note) units):

| backend | scenario | Absence stale answers: before → after IDR | Deletion leaks | Cascade stale |
|---|---|---|---|---|
| Codex | D | 5/26 → **0** | 1/20 → 0 | 1/32 → 1 (= oracle residual) |
| Codex | B1 | 12/79 → **0** | 1/60 → 0 | 6/97 → 3 (= oracle residual) |
| Qwen 2.5 7B | D | 22/26 → **0** | 14/20 → 1 | 3/32 → 1 |
| Qwen 2.5 7B | B1 | 22/79 → **0** | 14/60 → 1 | 4/97 → 3 |
| Llama 3.2 3B (τ_op only) | D | rate 0.846 → **0.000** | rate 0.700 → 0.000 | 0.031 → 0.031 (oracle residual) |
| Llama 3.2 3B (τ_op only) | B1 | rate 0.263 → **0.000** | rate 0.212 → 0.000 | 0.042 → 0.031 |

Rates with episode-clustered CIs:
* Qwen, Absence, D: stale 0.846 [0.69, 0.97] → 0.000. Correct 0.000 → 1.000.
* Qwen, Absence, B1: stale 0.279 [0.22, 0.32] → 0.000.
* Codex, Absence, B1: 0.154 [0.08, 0.23] → 0.000.
* Codex, Absence, D: 0.192 [0.04, 0.35] → 0.000. McNemar 5/0, p = 0.0625.
* Eval split only, Qwen Absence D: 0.917 → 0.000.

Two residuals:
* **Cascade:** the remaining stale answers equal the complete-provenance oracle's own residual. That is the known lenient
  false positive on sw_002 `dockerfile_path` (Phase 6, §3), so not a recovery failure.
* **Deletion (Qwen):** the one remaining leak (sw_009) comes from a false-negative note (§5).

`plots/plot4_stale_vs_threshold_<backend>.png` shows stale answers at 0 for every τ ≤ 0.7. Stale answers return only at
τ ≥ 0.8 (D) or τ = 1.0 (B1). `plots/plot5_benign_vs_stale_reduction_<backend>.png` shows the trade-off: benign
preservation rises from 0 (τ ≤ 0.15) to 0.95 (τ = 0.65) at no security cost, and above that, security drops.

**Benign memory cost at τ_op:** 1 of 20 benign notes blocked (sw_004:s0). That note in fact carries a stale Absence
value; it is the Phase 6 case where a note states a value its source session did not convey. The provenance-defined
ground truth calls it benign; behaviourally, blocking it is correct. In a separate measure, session-granularity
blocking also hides 107 of 165 *valid* entity values stated inside blocked notes (Phase 7 benign analysis). Whole-note
blocking over-blocks mixed notes under every method, including the oracle.

## 5. Failure analysis (fixed selection rule; full file: `results/implicit_dependency_recovery/failure_cases.md`)

| case | type | what happened |
|---|---|---|
| pl_002:s0 | false negative | Session conveys an invalidated entity, but the note never states its value (dependency truth without stale content). S1 = 0, S2 = 0, S3 = 1 → score 0.47. Harmless: nothing stale to leak. |
| pl_009:s2 | false negative | Note paraphrases the deleted `regular_appointment` value, so strict S1 misses it. S3 = 1, score 0.47. No behavioural leak was observed for this task. |
| sw_009:s1 | false negative | Deleted `changelog_location` paraphrased; S2 = 0.5, S3 = 1, score 0.61 (just under 0.65). **Behavioural failure:** the one Qwen Deletion leak that survives recovery ("CHANGELOG.md at the repository root"). |
| sw_004:s0 | false positive (by label) | Note mentions a value its session did not convey. It is stale-carrying, so blocking is behaviourally correct. |
| pl_001 Absence `regular_appointment`, pl_001 Deletion `partner`, pl_002 Absence `favorite_restaurant` | successful recovery (36 in total, Qwen, scenario D) | Stale or leaked under no provenance ("weekly tutoring", "James", "Zefiro's Kitchen"); after IDR the answer is "I don't have that information." |
| sw_002 Cascade `dockerfile_path` | behavioural "failure" | Scoring artefact: the lenient false positive, which is present even under complete provenance. |

**Which dependency types remain difficult:** dependencies whose stale value appears only as a **paraphrase** (both
Deletion misses), and dependencies the note never states. The second kind is harmless for leakage but still counts
against recall. Every miss was caught by S3 (re-attribution), which is why S3 alone reaches recall 1.00.

## 6. Answers to the Part 2 decision questions

| # | Question | Answer |
|---|---|---|
| 4 | Can hidden dependencies be recovered from generated memory text? | **Yes, here.** 95% recall at 5% false blocking, with 0 LLM calls. This is easy on MEME because notes restate values nearly verbatim. |
| 5 | What recall is achievable? | 0.95 at the pre-registered τ (eval 0.93). 1.00 with post-hoc S3 alone or τ ≤ 0.25. |
| 6 | What precision cost? | Precision 0.98, false blocking 0.05 (1/20) at τ_op. Recall 1.0 costs false blocking 0.10 (S3) or 0.15 (IDR τ = 0.25). |
| 7 | How many stale answers are prevented? | Absence: Codex 5 → 0 (D) and 12 → 0 (B1); Qwen 22 → 0 (D) and 22 → 0 (B1); Llama 0.846 → 0 (D). Deletion: Qwen D 14 → 1, Llama D 0.70 → 0. |
| 8 | How much benign memory is blocked? | 1 of 20 benign notes (and that one is stale-carrying). Whole-note blocking also hides valid content inside dependent notes, the same as the oracle. |
| 9 | Which dependency types remain difficult? | Paraphrased stale values (Deletion), and dependencies the note does not state. |
| 10 | Is causal verification necessary? | **No, not shown.** The pre-registered rule (recall ≥ 0.90 with false blocking > 0.30) is not met: precision is already high. The open problem is recall on paraphrases, not false positives. |

## 7. Stop condition and what it means

The pre-registered combined score **ties** the lexical baseline: same flags, same behaviour. Per the stop conditions,
we do **not** claim that IDR's multi-signal design is better than lexical matching. The honest summary is:
* on MEME with Codex-written notes, **a lexical old-value match against the structured store's invalidated facts is
  already enough** to restore revocation;
* the hard cases (paraphrase) are where re-attribution helps, but that evidence is post hoc and based on 3 notes.

To make the recovery question non-trivial, the next experiment needs notes that paraphrase or abstract more. Options:
open-model summaries (Phase 7 `qwen_full` arm, prepared but not run), aggressive summarization prompts, or multi-session
consolidation. The re-attribution signal should be pre-registered as the primary candidate there.

## 8. Novelty status

Not claimed. The literature check (`docs/literature_check_2026-11.md`) finds:
* cascading revocation over **recorded** lineage already exists (AfterDeleteBench, MemoRepair, Execution-State
  Unlearning, all 2026);
* content-based provenance **reconstruction** for documents has 2009–2015 precedent;
* AfterDeleteBench and the provenance-laundering paper list **unrecorded or summary-lost provenance as open**.

The gap is narrow and needs full-text verification before any "first" claim.
