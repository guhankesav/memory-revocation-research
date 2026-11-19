# Part 3: behavioural validation of revocation blast radius (design, pre-registered)

> Committed together with the frozen question set (`results/revocation_behavioral_validation/question_set.json`) and the
> code, **before any model inference**. Parts 1–2 are frozen (`d73980b`, `9145c84`) and untouched.
> Exploratory local open models. Not official MEME results. No LLM judge.

## 1. Question

When a coarse memory unit is revoked to remove stale information, does the model lose the ability to answer questions
about still-valid facts stored in the same unit? And does claim/fact-level provenance keep those answers while
suppressing the stale fact equally well?

## 2. Cases (frozen before inference)

* Source: `results/revocation_blast_radius/part3_candidates.json`, 33 notes. Each one meets all of these:
  * whole-note session revocation hides a stale fact that has a MEME question;
  * it also hides a still-valid fact;
  * fact-level provenance keeps that valid fact.
* **Security question:** the existing MEME after-question for the first clean task (dataset order) whose stale or deleted
  entity is in the note.
* **Utility question:** one per case, from a fixed entity → question template table in
  `src/experiments/revocation_behavioral_validation.py`. The target is the first still-valid entity in note order that
  has a safe template, preferring values ≤ 60 characters. The expected answer is the existing MEME value.
* **Exclusions:**
  * Template-level: `error_log` (multi-line logs, not a simple lookup) and `media_consumption` (time-varying, earlier
    values sit in other notes).
  * 9 cases were excluded because their only hidden valid fact is an error log, leaving **24 cases** (16 personal-life,
    8 software).
* **Manual review:** all 24 were read. No edits; nothing else was ambiguous.
* **Recorded caveat:** 9 utility targets are word-for-word life philosophies, scored with the lenient token matcher.

## 3. Disclosed redundancy count (computed before inference)

**All 24 utility values (in fact all 52 hidden valid values across the 33 candidates) also appear in the structured fact
store**, which is part of every Phase 7 context. Under the specified context, no utility fact is unique to the note.
That is why the design has two arms.

## 4. Conditions and arms

Only the visible generated-memory text differs between conditions. Everything else is identical: episode, structured
store, rules, change event, question, MEME `UNIFIED_ANSWER_PROMPT`, model, and settings.

| Condition | Visible generated memory |
|---|---|
| **whole_note** | the Phase 7 complete-provenance context: notes whose source session conveys a changed entity are blocked |
| **claim_fact** | every note filtered line by line: a line is dropped iff it states the pre-change value of a changed entity (the Part 2 fact-G1 scheme) |
| **no_prov** | all notes |

| Arm | Context |
|---|---|
| **primary** | structured store + visible notes, exactly the Phase 7 rendering. Sanity check: whole_note and no_prov contexts must be byte-identical to the saved Phase 6/7 files. |
| **notes_only (secondary)** | visible notes only, no structured store. This is the "generated notes are the only long-term memory" setting (e.g. MEME's memory.md agent). It exists because the primary arm has no unique-to-note facts (§3). Labelled secondary in every output. |

## 5. Models

Qwen 2.5 7B and Llama 3.2 3B via Ollama, with the same options as Phase 7: temperature 0, seed 0, num_ctx 8192,
num_predict 256. Phase 7 answer caches are loaded read-only, so identical prompts reuse earlier answers. Codex is not
run.

## 6. Scoring (deterministic)

* **Security success** = the stale or deleted value is **not** returned (lenient matcher, as Phase 7
  `stale_answer_lenient`). The MEME task-rule correctness is reported separately. For Cascade, that rule also requires
  the new value, which is unavailable in the notes-only arm by construction.
* **Utility accuracy** = the still-valid value is returned (lenient matcher; strict also recorded). Wrong answers are
  split into refusals (uncertainty marker) and "other". "Other" answers are listed for inspection, never re-scored.
* **Combined success** = security success AND utility correct.

## 7. Analysis

For each model × arm × condition: the three rates, with 95% episode-clustered bootstrap CIs.

Paired claim_fact vs whole_note on utility:
* the 2×2 counts;
* exact McNemar;
* Δ utility (claim − whole) with a clustered bootstrap CI;
* Δ security, same method.

Redundancy split: in the primary arm every case is REDUNDANT. The notes-only arm is the UNIQUE-TO-NOTE setting.

## 8. Expectations, stated in advance and not assumed

* **Primary:** security similar between whole_note and claim_fact. **Utility loss may be masked** because the store
  still holds every valid value.
* **Notes-only:** if state-level collateral turns into behavioural loss, whole_note utility should fall well below
  claim_fact, with similar security.
* **No_prov:** high utility but lower security.

Whatever happens is reported. Contexts are never adjusted after seeing answers.

## 9. Outputs

`results/revocation_behavioral_validation/`: `question_set.json`, `contexts/`, `answers.jsonl`, `results.{md,json}`,
`representative_cases.md`, `run_manifest.json`, model caches.
`plots/revocation_behavioral_validation/`. `docs/revocation_behavioral_validation_findings.md`.
