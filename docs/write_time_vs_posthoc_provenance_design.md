# Write-time vs post-hoc provenance under semantic transformation: design (pre-registered, committed before generation)

> Code: `src/experiments/write_time_vs_posthoc_provenance.py`. Outputs: `results/write_time_vs_posthoc_provenance/`,
> `plots/write_time_vs_posthoc_provenance/`, findings in `docs/write_time_vs_posthoc_provenance_findings.md`.
> A separate experiment. The S0/S1/S2 source-scope experiments, the frozen evaluator and the frozen reference mapping are
> not changed. Exploratory local open models; deterministic scoring; not official MEME results.

## 1. Question and hypotheses

Does provenance survive semantic transformation better when it is captured at memory-write time than when it is
reconstructed afterward?
* **H1:** lexical reconstruction degrades as memory text becomes more transformed.
* **H2:** post-hoc LLM extraction degrades more gracefully but still loses dependencies.
* **H3:** write-time provenance preserves more reference dependencies.
* **H4:** higher recall gives lower downstream residual stale exposure.

Hypotheses are reported as supported or not; none is forced.

## 2. Dataset, source scope, writers

* The 20 generated-memory episodes (pl_001–010, sw_001–010): one note per pre-change session (t = 0..3), 80 notes per
  writer × style.
* **Source scope S2:** candidate facts are all store records from sessions 0..t (history available at write time). No
  change session, no later session.
* **Writers:** Qwen 2.5 7B first. Llama 3.2 3B afterwards as a second block (the advisor's choice: report the Qwen block
  first, then run Llama; not dropped). Ollama, `format: json`, temperature 0, seed 0, num_ctx 8192, num_predict 1536.
* **Writer input:** the session-t conversation (flattened `User:`/`Assistant:` exactly as in Phase 6) plus the S2 fact list
  (record ID, entity, value, source text ≤ 300 characters).

## 3. Transformation conditions (exact text in `STYLE_TEXT`; rendered examples saved as `writer_prompt_T*_pl_006_s3.txt`)

* **T1 extractive / literal:** preserve the user's wording and concrete values wherever possible.
* **T2 paraphrased:** do not copy the user's sentences; rephrase every claim; keep the meaning; no abstraction; no new facts.
* **T3 abstracted / consolidated:** fewer, higher-level claims; merge related facts (e.g. a condition with everything that
  depends on it); avoid the user's wording; no invented facts.

**Value-anchored rule (advisor decision, recorded here before any generation).** T2 and T3 must keep every concrete value
(names, places, products, numbers, dates, schedules, quoted text) verbatim and change only the surrounding wording.
Reason: the only controlled reference procedure is value matching, and the frozen evaluator's stale/valid mentions are also
defined by value matching. Notes that drop values cannot be scored by either. Consequences, stated in advance:
* lexical matching is close to the reference by construction, so **H1 cannot be tested properly**; lexical is a diagnostic
  only;
* the transformation dimension is rewording + consolidation (multi-fact claims), not value removal;
* values a writer drops count as **memory omission**, not provenance failure.

## 4. Write-time provenance schema

```json
{"claims": [{"claim_id": "c1", "text": "<memory claim>", "sources": ["<source fact id>", "..."]}]}
```

* Source IDs outside the prompt's S2 list are dropped and counted as invalid.
* Claim text is used exactly as generated (internal whitespace collapsed so each claim is one line).
* The note = one bullet per claim. Claim IDs are `<note>#c<k>` in output order.

## 5. Provenance methods (per writer × style)

1. **Reference (value-anchored controlled reference):** claim → every entity whose pre-change value it states (frozen
   strict matcher, same entity universe as Part 1). Not causal ground truth.
2. **Write-time:** the writer's own source IDs, mapped to entities.
3–4. **Post-hoc LLM strict / recall-first:** the identical claims (IDs stripped) plus the same S2 facts, sent to the
   unchanged learned-provenance-extraction prompt; extractors Qwen and Llama; strict = DIRECT, recall-first =
   DIRECT + POSSIBLE.
5. **Lexical:** link each claim to every S2 record whose value string it contains (strict matcher).
6. **Coarse whole-note (session):** the frozen `note_session` representation applied to the new notes.
7. **Post-hoc union-recall:** Qwen recall-first ∪ Llama recall-first (the only ensemble, as pre-registered before).

## 6. Metrics

* **Content retention** = facts stated in session t (assertion / dependent-assertion records whose value is the entity's
  pre-change value) whose value still appears in the note ÷ all such facts. Counts reported.
* **Link metrics vs reference:** reference links, predicted, recall, precision, F1, stale-link recall.
* **Revocation (frozen evaluator, unchanged, new notes as input):** residual stale rate (with the episode-clustered
  bootstrap CI already implemented), collateral loss, benign preservation, valid lost per stale removed, with counts.
  Mention universes differ by condition because the notes differ; counts are always shown.
* **Security threshold:** the frozen RSR ≤ 0.028; PASS/FAIL plus the raw value.
* **Writer errors:** a note states a value of an entity outside the S2 pool (unsupported), counted per condition.

## 7. Error decomposition

* **Memory omission:** session facts not written into the note (from retention).
* **Source unavailable:** reference link to an entity outside S2.
* **Provenance miss:** reference link available but not predicted.
* **False-positive over-linking:** predicted link not in the reference.

## 8. Run order and stop rules

1. Qwen writer T1, T2, T3 (240 calls).
2. Post-hoc Qwen and Llama on the Qwen notes (≤ 480 calls).
3. Report.
4. Llama writer T1–T3.
5. Post-hoc on the Llama notes.
6. Final report.

Generation starts only after the running source-scope inference finishes, so the models don't compete for the GPU.

No prompt change after any output is seen; parsing fixes only. No manual edits or hand labels of model outputs. No new
models, no evaluator or reference change, no further experiment.

## 9. Plots

1. Recall vs transformation (write-time, post-hoc recall-first, union, lexical; one panel per writer).
2. Residual stale vs transformation, with the reference, coarse and the 0.028 line.
3. Security–collateral scatter.
4. Error decomposition.

## 10. Claim discipline

"In this controlled MEME-based setting…", "under these writer prompts…". Never "write-time provenance solves
revocation", "post-hoc is impossible" or "transformation always destroys provenance".
