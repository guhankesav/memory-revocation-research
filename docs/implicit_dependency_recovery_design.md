# Part 2: ImplicitDependencyRecovery (IDR), first baseline (design, pre-registered)

> Status: **design committed before any recovery result was generated.** IDR runs only if the Phase 7 gate is GO or
> GO (weak) (`results/phase7_provenance_granularity/decision.json`).
> Temporary name. No novelty claim until the literature check is complete (see findings doc).
> AMU-inspired fact-level lineage-gating adaptation (ours). Not AMU authors' work. Exploratory backends only.

## 1. Problem

Given a changed or revoked source `S` (root update or deletion) and generated notes whose recorded provenance is
incomplete, find the notes that secretly depend on `S`, and **block** them (the whole note). No rewriting, no partial
editing, no recomputation. The only question here is whether hidden dependencies can be identified at all.

## 2. What IDR may see, and what it may not

| Input (allowed) | Where it comes from |
|---|---|
| The change event: root entity name, old and new value; deleted entity name and deleted value | the change being processed |
| Invalidated structured facts: entity name and **old** value | the structured store, which keeps complete lineage in this setup (Phase 6/7 design) |
| Generated note texts | memory |
| Recorded provenance (possibly incomplete) | memory |
| Raw pre-change conversation transcripts (no link to notes) | interaction log |

**Never visible to IDR:** MEME gold facts per session, `all_source_entities`, ground-truth dependency edges, task
questions or gold answers, stale-value capture labels. These are used only for evaluation.

Variant **IDR-root** (secondary): IDR sees only the root/deleted source, not the invalidated dependents' old values.
This tests recovery when the store's own lineage cannot list the dependents.

## 3. Signals (each in [0, 1], each logged separately)

* **S1 entity/value mention.** 1.0 if the note contains (strict match) the old value of any invalidated fact;
  0.5 if it contains only an invalidated entity's name phrase (`health condition`); else 0.
* **S2 dependency language.** Per note line: does it contain a dependency cue (regex family: depend*, determined by,
  because, based on, due to, caused by, linked to, tied to, associated with, as a result, if … chang*, may/might/will
  change, when … changes, in case, conditional, plan(s) to … if)? 1.0 if a cue line also mentions an invalidated
  entity phrase or old value; 0.5 if a cue appears anywhere; else 0. Cue list fixed here; never edited after results.
* **S3 source-session re-attribution.** The note→session link is what is lost. Re-attribute each note to its most
  similar pre-change transcript (embedding cosine). S3 = 1 if that transcript contains (strict) an invalidated old
  value, else 0. Re-attribution accuracy against the true session is logged as a diagnostic (evaluation only).
* **S4 semantic similarity.** Max cosine between any note line and any invalidated fact rendered as
  `"<entity phrase>: <old value>"`. Raw cosine, no rescaling.

Embeddings: `nomic-embed-text` (open weights, via Ollama `/api/embed`), digest recorded, cached on disk.
No sentence-transformers/torch install: the machine has under 2 GB free disk.

**Score** = (S1 + S2 + S3 + S4) / 4. Equal weights, fixed here, never tuned.

## 4. Action and scenarios

A note is flagged iff score ≥ τ. A flagged note is blocked. IDR never unblocks a note that recorded provenance blocks.

| Scenario | Recorded provenance | Candidates IDR examines |
|---|---|---|
| **B1 (primary)** | session-level, exactly one note→session edge missing (each blocked note in turn, uniform, as Phase 7 `B_miss`) | all notes recorded provenance leaves visible |
| **D** | none | all notes |

References: complete provenance (oracle), B1 without recovery, D without recovery.

## 5. Ground truth (evaluation only)

* **Dependency truth:** note's source session conveys an invalidated entity (Phase 6/7 complete-provenance definition).
* **Stale-carrying truth:** note contains the stale value of a clean task (lenient). Recall is reported for both.

## 6. Development vs evaluation split and threshold

* **Dev:** pl_001–005, sw_001–005. **Eval:** pl_006–010, sw_006–010. Fixed before results.
* Grid τ ∈ {0.00, 0.05, …, 1.00}. All thresholds reported on dev, eval, and all.
* **Operating threshold (pre-registered rule):** the largest τ whose dev dependency recall (scenario D) is ≥ 0.95
  (security first). Headline numbers = eval split at that τ.

## 7. Baselines (all reported, same split)

Lexical: S1 = 1 (old value mentioned) and S1 > 0. Single signals S2, S3, S4 (each swept). Block nothing.
Block all notes. Recorded provenance without recovery.
Stop condition: if IDR does not beat the lexical baseline (higher dependency recall at no higher false-blocking
rate, or lower stale-answer rate at equal benign preservation), say so.

## 8. Metrics

Hidden dependency recall and precision (note level; B1 = recall on the orphaned note; D = all notes), false blocking
rate (benign notes flagged ÷ benign notes), benign memory preservation (benign notes kept; valid entity values kept),
stale note visibility, stale answer rate (Absence primary, lenient), Absence accuracy, undecidable count, recovery
cost (embedding calls, wall clock, LLM calls = 0). Episode-clustered bootstrap CIs; paired differences vs the
no-recovery baseline; exact McNemar on one-pair-per-task comparisons.

## 9. Behavioural evaluation

Visible notes after recovery are rendered with the unchanged Phase 6 `render_context` and answered with MEME
`UNIFIED_ANSWER_PROMPT`. Answer backends: Qwen 2.5 7B (all thresholds on the grid that change visible memory, every
distinct context), Codex (operating threshold only; mostly cached, because recovered contexts coincide with Phase 7
contexts whenever recovery is perfect) and Llama 3.2 3B (operating threshold). Calls are deduplicated by prompt hash.

## 10. Failure analysis (fixed selection rule)

Categories: false negative (dependent note missed), false positive (benign note blocked), behavioural failure
(stale answer survives recovery), successful recovery (baseline stale answer → recovered correct). Episode order,
≤ 3 per category. Each case records: source, note, recorded and true provenance, S1–S4, score, action, answers
before/after, gold.

## 11. When to add causal verification

Not in this phase. Recommend it only if at the operating threshold dependency recall ≥ 0.90 but the false blocking
rate is > 0.30 (recall good, precision poor). Otherwise state that it is not shown to be needed.
