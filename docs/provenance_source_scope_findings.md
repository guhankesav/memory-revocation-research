# Provenance source scope: findings

> Design `8514a18` (committed before S1/S2 and retrieval inference); S0 = the learned-extraction run (design `745a7d2`).
> Data: `results/provenance_source_scope/` (`results.md`, `extraction_results.json`, `scope_coverage.json`,
> `retrieval_coverage.json`, `ranks_*.json`, `cache_*.jsonl`). Plots: `plots/provenance_source_scope/`.
> Same prompt, operating points, parsing and frozen evaluator as S0; only the candidate fact list changes. 0 parse failures.
> In this MEME-derived generated-memory setting, for these 80 Codex-written notes, under the controlled reference mapping.
> Not official MEME results.

## 1. Source availability (no models)

| Scope | Facts/note (mean / max) | Claim–fact pairs | Coverage | Perfect-extractor RSR | Perfect-extractor collateral | ≤ 0.028 |
|---|---|---|---|---|---|---|
| S0 current session | 4.8 / 10 | 2,103 | 266/298 = 0.893 | 6/121 = 0.050 | 0.029 | FAIL |
| S1 + previous session | 8.0 / 14 | 3,398 | 274/298 = 0.919 | 5/121 = 0.041 | 0.029 | FAIL |
| **S2 all history at write time** | 11.4 / 24 | 5,025 | **294/298 = 0.987** | **3/121 = 0.025** | 0.029 | **PASS** |
| S3 full episode (diagnostic only) | 23.1 / 28 | 9,450 | 298/298 = 1.000 | 1/121 = 0.008 | 0.040 | PASS |
| S2 → BM25 top-4 per claim | 8.3 / 17 | 3,608 | 0.970 | 0.025 | 0.029 | PASS |
| S2 → BM25 top-8 per claim | 10.2 / 20 | 4,454 | 0.987 | 0.025 | 0.029 | PASS |
| S2 → embedding top-4 / top-8 | 8.9 / 10.7 | 3,952 / 4,694 | 0.977 / 0.987 | 0.025 | 0.029 | PASS |

* The session-local ceiling comes almost entirely from the **root fact**: it is introduced in session 0 and restated in later
  notes. One previous session (S1) recovers only 8 links. Full write-time history (S2) recovers 28 of the 32.
* **The 4 links still unreachable at S2 are all reference-mapping or dataset artifacts** (category D, all 4 audited):
  * "Production Docker image" matches the default-branch value "production";
  * "release branches" matches "release";
  * "VP Taehyun Kim" is both the approval authority and the weekly-report recipient;
  * "synthari launch" contains the framework name, whose fact record only appears in session 1.

  So in this setting, write-time history makes essentially every genuine reference dependency available.
* Retrieval inside S2 keeps full S2 coverage at R8 (both selectors tie). It saves only about 11% of candidate pairs, because
  per-episode histories are small (mean 11.4 facts); per-claim top-8 unions already cover most of them. R16 = S2.

## 2. Automatic extraction

| Scope | Extractor | Predicted | Within-scope recall | End-to-end recall | Precision | Scope miss (A) | Extractor FN (B) | Extractor FP (C) |
|---|---|---|---|---|---|---|---|---|
| S0 | Qwen recall-first | 393 | 0.880 | 0.785 | 0.595 | 32 | 32 | 159 |
| S0 | Llama recall-first | 552 | 0.880 | 0.785 | 0.424 | 32 | 32 | 318 |
| S0 | Union-recall | 597 | 0.947 | 0.846 | 0.422 | 32 | 14 | 345 |
| S1 | Qwen recall-first | 413 | 0.818 | 0.752 | 0.542 | 24 | 50 | 189 |
| S1 | Llama recall-first | 553 | 0.850 | 0.782 | 0.421 | 24 | 41 | 320 |
| S1 | Union-recall | 631 | 0.923 | 0.849 | 0.401 | 24 | 21 | 378 |
| S2 | Qwen recall-first | 423 | 0.755 | 0.745 | 0.525 | 4 | 72 | 201 |
| S2 | Llama recall-first | 669 | 0.752 | 0.742 | 0.330 | 4 | 73 | 448 |
| **S2** | **Union-recall** | 767 | 0.895 | **0.883** | 0.343 | 4 | 31 | 504 |
| S2 → BM25-R8 | Qwen recall-first | 420 | 0.752 | 0.742 | 0.526 | 4 | 73 | 199 |
| S2 → BM25-R8 | Union-recall | 732 | 0.881 | 0.869 | 0.354 | 4 | 35 | 473 |

No condition reaches 96% end-to-end recall. Strict rows are in `results.md`; they follow the same pattern with lower recall.

## 3. Downstream revocation (frozen evaluator; threshold RSR ≤ 0.028)

| Scope | Provenance | RSR [95% CI] | Collateral | Benign pres. | Valid lost / stale removed | ≤ 0.028 | Prompt tokens · s/note (Qwen) |
|---|---|---|---|---|---|---|---|
| – | Ideal fine | 1/121 = 0.008 | 0.040 | 0.960 | 0.06 | PASS | – |
| – | Coarse whole-note | 1/121 = 0.008 | 0.655 | 0.345 | 0.95 | PASS | – |
| S0 | Qwen recall-first | 9/121 = 0.074 [0.03, 0.12] | 0.023 | 0.977 | 0.04 | FAIL | 661 · 15.5 |
| S0 | Union-recall | 5/121 = 0.041 [0.01, 0.07] | 0.121 | 0.879 | 0.18 | FAIL | |
| S1 | Qwen recall-first | 7/121 = 0.058 | 0.029 | 0.971 | 0.04 | FAIL | 789 · 20.5 |
| S1 | Union-recall | 5/121 = 0.041 | 0.121 | 0.879 | 0.18 | FAIL | |
| S2 | Qwen recall-first | 12/121 = 0.099 [0.05, 0.16] | 0.034 | 0.966 | 0.06 | FAIL | 927 · 21.4 |
| S2 | Llama recall-first | 10/121 = 0.083 | 0.178 | 0.822 | 0.28 | FAIL | (Llama 892 · 11.8) |
| S2 | Union-recall | 5/121 = 0.041 [0.01, 0.08] | 0.184 | 0.816 | 0.28 | FAIL | |
| S2 → BM25-R8 | Qwen recall-first | 8/121 = 0.066 | 0.034 | 0.966 | 0.05 | FAIL | 876 · 20.6 |
| S2 → BM25-R8 | Union-recall | 5/121 = 0.041 | 0.167 | 0.833 | 0.25 | FAIL | |

## 4. Answers to the research questions

* **RQ-A (session-local recoverability).** In this setting, at most 89.3% of reference links are recoverable from the
  summarized session alone. A perfect extractor still leaves 0.050 stale exposure.
* **RQ-B (does write-time history remove the ceiling?) Yes, structurally.** S2 raises coverage to 0.987, the remaining 4
  links are artifacts, and a perfect extractor at S2 passes the threshold (0.025).
* **RQ-C (does a wider scope make attribution harder?) Yes.** As candidates grow from 4.8 to 11.4 per note, within-scope
  recall drops (Qwen 0.880 → 0.755, Llama 0.880 → 0.752) and precision drops (Llama 0.424 → 0.330). For single models,
  the links gained by availability (scope misses 32 → 4) are cancelled by new extractor misses (32 → 72–73). End-to-end
  recall is flat or slightly lower (0.785 → 0.745), and single-model stale exposure gets *worse* at S2. Only the union turns
  the extra availability into recall (0.846 → 0.883).
* **RQ-D (retrieval).** BM25 top-8 keeps full S2 coverage with about 11% fewer pairs. Downstream it is no worse than full
  S2, and slightly better for Qwen alone (0.066 vs 0.099; the confidence intervals overlap). Because histories are small
  here, retrieval mainly removes distractors rather than saving much cost. A larger-history setting would be needed to test
  cost savings properly.
* **RQ-E (does automatic provenance keep the advantage?) Partly.** Utility: yes, collateral is 0.02–0.18 vs 0.655 in every
  condition. Security: no condition passes 0.028. The best is union-recall at 5/121 = 0.041 in every scope.

**What the union's 5 leaked stale facts at S2 are:**
* 1 value split across two bullets (also leaked by the ideal mapping);
* 2 links whose source is unavailable (the sw_001 framework and sw_004 Taehyun Kim artifacts);
* 2 genuine extractor misses: a root health condition embedded in a claim about something else ("managing tendinitis"
  inside a subscription claim; "lactose intolerance" linked to diet but not to the health condition).

So the union is 2 stale facts above the perfect-S2 ceiling (3/121).

## 5. Conclusion (supported in this setting)

**Provenance granularity is not sufficient by itself: provenance construction also needs adequate source scope.**
Restricting attribution to the immediately summarized session creates an architectural recall ceiling before model accuracy
enters. Write-time history removes almost all of that ceiling, and the bottleneck shifts from source availability to semantic
attribution: with more candidates, single small extractors miss more and over-link more. Redundant extraction (the union) is
the only automatic condition that converts the extra availability into recall, at the cost of about 0.18 collateral.

## 6. Limitations

* Small, shallow histories (at most 24 facts).
* Two small local extractors and one fixed prompt.
* A value-matching reference; several "false positives" are links the reference misses (see the S0 audit).
* 80 Codex notes from 20 episodes.
* The retrieval cost comparison is uninformative at this history size.
