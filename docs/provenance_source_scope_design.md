# Provenance source scope: design (pre-registered, committed before S1/S2 and retrieval inference)

> Code: `src/experiments/provenance_source_scope.py`. Builds on the learned-provenance-extraction experiment
> (design `745a7d2`), whose prompt, parsing rules, operating points and evaluation are reused **unchanged**; only the
> candidate fact list changes. Outputs: `results/provenance_source_scope/`, `plots/provenance_source_scope/`, findings in
> `docs/provenance_source_scope_findings.md`. Exploratory local open models; deterministic scoring; not official MEME
> results; no frozen file is modified.

## 1. Question

How much historical source context must an automatic provenance extractor inspect so that the provenance it builds is
complete enough for safe revocation? The S0 run (current session only) has a structural ceiling, found before inference:
266/298 reference links reachable (0.893), and a perfect extractor limited to S0 still leaves 6/121 = 0.050 stale facts
visible, above the frozen threshold of 0.028.

## 2. Independent variable: source scope (only what exists when the note is written)

For a note written after session t:

| Scope | Candidate facts | Status |
|---|---|---|
| **S0** | session t | the existing run (design `745a7d2`), unchanged |
| **S1** | sessions t−1 and t | realistic |
| **S2** | sessions 0..t (all history available at write time) | main realistic condition |
| **S3** | the whole episode, including later sessions | **diagnostic only; not deployable** |

Records are listed in the store's original order (session, then fact ID). Future sessions are never included in S0–S2 or
in any retrieval condition.

## 3. Deterministic coverage (computed before this commit, no model calls)

Reference = the **controlled reference provenance mapping** (frozen `part1_claims.jsonl` `parents`, 298 links). A link
is reachable if its entity has a record in the candidate pool. The perfect-extractor ceiling = the reachable reference
links plugged into the frozen Part 1 evaluation.

| Scope | Facts/note mean / median / max | Claim–fact pairs | Prompt chars (mean) | Reachable | Coverage | Ceiling RSR | Ceiling collateral | Threshold 0.028 |
|---|---|---|---|---|---|---|---|---|
| S0 | 4.8 / 4 / 10 | 2,103 | 2,469 | 266 | 0.893 | 6/121 = 0.050 | 5/174 = 0.029 | FAIL |
| S1 | 8.0 / 8 / 14 | 3,398 | 2,859 | 274 | 0.919 | 5/121 = 0.041 | 5/174 = 0.029 | FAIL |
| S2 | 11.4 / 10 / 24 | 5,025 | 3,276 | 294 | 0.987 | 3/121 = 0.025 | 5/174 = 0.029 | PASS |
| S3 | 23.1 / 23.5 / 28 | 9,450 | 5,375 | 298 | 1.000 | 1/121 = 0.008 | 7/174 = 0.040 | PASS |

The 4 links unreachable at S2 are all in session-0 notes (sw_001:s0#c3 framework, sw_003:s0#c3 default_branch,
sw_004:s0#c2 weekly_report_recipient, sw_008:s0#c0 default_branch): the note states a value whose fact record belongs to
a later session. They are pre-registered for the reference-mapping audit (category D).

## 4. Extractors (unchanged from 745a7d2)

Qwen 2.5 7B and Llama 3.2 3B via local Ollama, `format: json`, temperature 0, seed 0, num_ctx 8192, num_predict 1024.
Same prompt template; only the SOURCE FACTS block differs. Operating points: **strict** (DIRECT), **recall-first**
(DIRECT + POSSIBLE). The only ensemble is **union-recall** = Qwen recall-first ∪ Llama recall-first. Prompts are never
tuned after results. Identical prompts reuse the cache (e.g. S1 = S0 for session-0 notes). The same parsing rules apply.

LLM runs: **S1 and S2** for both models (S0 is the existing run). S3 is coverage-only (diagnostic). Run order: Qwen S1,
Qwen S2, Llama S1, Llama S2, then retrieval.

## 5. Retrieval-constrained historical scope (inside S2 only)

* Query = claim text. Documents = the note's S2 records, rendered `"<entity>: <value>. <source text>"`.
* Selectors (both existing in the project; no downloads):
  * **BM25**: `bm25s` 0.3.16, `method="lucene"`, default tokenizer, the settings of MEME's own BM25 agent
    (`external/meme/code/agents/bm25_memory.py`), run in `.venvs/meme`;
  * **Embedding**: `nomic-embed-text` via the project's cached `OllamaEmbedder`, cosine similarity.
  * Ties broken by original record order.
* Per claim, take the top k ∈ {4, 8, 16}. The note's candidate list = the union over its claims, in original record order
  (the prompt is per note). **RALL** = all S2 facts (identical to S2).
* Coverage, candidate facts and pair counts for R4/R8/R16/RALL are computed for both selectors before any retrieval LLM call.
* **Pre-registered selection rule (avoids unnecessary calls):** LLM extraction runs on R8 and R16 for **one** selector only,
  the one with the higher R8 coverage (tie → BM25). RALL reuses the S2 run. R4 is run only if its coverage is within 0.01
  of the S2 coverage (0.987).

## 6. Metrics (per scope/condition and extractor)

1. Reference-link coverage = reachable / 298.
2. Within-scope link recall = correct predicted links / reachable links.
3. End-to-end link recall = correct predicted links / 298 (with "≥ 0.96?" YES/NO).
4. Link precision. 5. Link F1 (precision with end-to-end recall). 6. Predicted links.
7–10. Residual stale rate, collateral loss, benign preservation, valid facts lost per stale fact removed: the frozen Part 1
evaluation, algorithm unchanged.

Security threshold: the frozen **RSR ≤ 0.028** (perfect coarse 0.008 + 0.02). PASS/FAIL plus the raw value; no new threshold.

Cost: candidate facts per note (mean/median/max), claim–fact pairs, mean prompt characters, mean prompt tokens and
latency from the Ollama response (when available).

## 7. Error decomposition

For every condition and extractor, the missed reference links are split into:
* **A. Source-scope miss:** the reference entity is outside the candidate pool.
* **B. Extractor false negative:** the entity is in the pool but not predicted.

Also counted:
* **C. Extractor false positive:** a predicted (claim, entity) link that is not in the reference.
* **D. Reference-mapping issue:** a manual audit of a small sample: the 4 S2-unreachable links plus about 10 B/C errors
  drawn with `random.Random(0)`.

## 8. Planned figures and tables

* Tables: scope coverage; perfect-extractor ceilings; automatic extraction; downstream revocation; retrieval coverage.
* Figure 1: scope/cost frontier (x = candidate pairs and prompt characters, y = coverage) for S0, S1, S2, R4/R8/R16/RALL.
* Figure 2: security–utility scatter (x = collateral, y = RSR) with ideal fine, perfect S0/S1/S2 ceilings, Qwen/Llama S0 and
  S2 recall-first, union S2, the best retrieval condition, and coarse whole-note; line at RSR = 0.028.
* Figure 3: missed reference links split into scope miss vs extractor miss.

## 9. Claim discipline and stop conditions

Results are for this MEME-derived generated-memory setting, these 80 Codex-written notes and the controlled reference
mapping. 0.893 is not a universal session-local ceiling. S3 is never presented as deployable. No other experiment; no
cross-writer replication without explicit instruction; no new models, prompts, thresholds or ensembles.
