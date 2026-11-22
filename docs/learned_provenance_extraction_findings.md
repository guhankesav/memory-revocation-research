# Learned claim→fact provenance extraction (S0): findings

> Design `745a7d2` (committed before inference); bookkeeping fix `4d71f1f` (run metadata only).
> Data: `results/learned_provenance_extraction/` (`results.md`, `results.json`, `predictions.jsonl`, `cache_*.jsonl` raw outputs,
> `prompt_example_pl_006_s3.txt`). Plots: `plots/learned_provenance_extraction/`.
> Qwen 2.5 7B and Llama 3.2 3B (local Ollama, temperature 0, seed 0, JSON mode); 80 + 80 calls; 0 parse failures.
> Reference = **controlled reference provenance mapping** (value matching), not causal ground truth. Not official MEME results.
> The source-scope follow-up (S1, S2, retrieval) is in `docs/provenance_source_scope_findings.md`.

## Question

Can an actual LLM infer claim→fact provenance well enough for fine-grained revocation to keep the benefits measured with
the reference mapping (residual stale 0.008, collateral 0.040), compared with coarse whole-note revocation
(0.008 / 0.655)?

## 1. Pool ceiling (found before inference)

The pre-specified candidate pool was the note's own source session. It contains only **266 of 298** reference links. The
missing 32 are mostly the episode root fact (introduced in session 0 and restated in later notes, e.g. "User has
pre-diabetes" in pl_006:s3). A perfect extractor restricted to this pool reaches recall **0.893**, residual stale
**6/121 = 0.050** and collateral 5/174 = 0.029. **It fails the frozen 0.028 threshold before any model is involved.**

## 2. Extraction quality

| Extractor | Predicted | TP | FN | FP | Recall | Precision | F1 | Stale-link recall | ≥ 0.96 |
|---|---|---|---|---|---|---|---|---|---|
| Pool ceiling (perfect extractor) | 266 | 266 | 32 | 0 | 0.893 | 1.000 | 0.943 | 0.811 | NO |
| Lexical pool baseline | 330 | 266 | 32 | 64 | 0.893 | 0.806 | 0.847 | 0.811 | NO |
| Qwen strict | 350 | 220 | 78 | 130 | 0.738 | 0.629 | 0.679 | 0.669 | NO |
| Qwen recall-first | 393 | 234 | 64 | 159 | 0.785 | 0.595 | 0.677 | 0.724 | NO |
| Llama strict | 466 | 225 | 73 | 241 | 0.755 | 0.483 | 0.589 | 0.685 | NO |
| Llama recall-first | 552 | 234 | 64 | 318 | 0.785 | 0.424 | 0.551 | 0.740 | NO |
| **Union-recall** | 597 | 252 | 46 | 345 | **0.846** | 0.422 | 0.563 | **0.780** | NO |

The lexical baseline reproduces the pool ceiling exactly on recall, because the reference *is* value matching. It is a
sanity check, not a competitor.

## 3. Revocation outcome (frozen evaluator, predicted graph plugged in)

| Provenance | Residual stale [95% CI] | Collateral | Benign pres. | Valid lost / stale removed | ≤ 0.028 |
|---|---|---|---|---|---|
| Ideal fine (reference) | 1/121 = 0.008 | 7/174 = 0.040 | 0.960 | 0.06 | PASS |
| Pool ceiling | 6/121 = 0.050 [0.01, 0.10] | 0.029 | 0.971 | 0.04 | FAIL |
| Qwen strict | 17/121 = 0.140 [0.08, 0.21] | 0.023 | 0.977 | 0.04 | FAIL |
| Qwen recall-first | 9/121 = 0.074 [0.03, 0.12] | 0.023 | 0.977 | 0.04 | FAIL |
| Llama strict | 15/121 = 0.124 [0.07, 0.18] | 0.098 | 0.902 | 0.16 | FAIL |
| Llama recall-first | 6/121 = 0.050 [0.02, 0.09] | 0.121 | 0.879 | 0.18 | FAIL |
| **Union-recall** | **5/121 = 0.041 [0.01, 0.07]** | **0.121** | 0.879 | 0.18 | FAIL |
| Coarse whole-note | 1/121 = 0.008 | 114/174 = 0.655 | 0.345 | 0.95 | PASS |

## 4. Answers

* **Primary question.** Not fully, at S0. No extractor reaches the ~96% recall the noise model predicts is needed, and none
  passes the 0.028 threshold. Every automatic graph keeps collateral far below coarse (0.02–0.12 vs 0.655), so the utility
  advantage survives; the security parity does not.
* **Finding B (bottleneck) is supported:** automatic provenance remains the practical bottleneck. Part of that is
  architectural: the session-local pool caps recall at 0.893 before model accuracy matters.
* **Finding C (union) is partly supported:** recall-first and union-recall move toward the security target as the noise
  experiment predicted (Qwen strict 0.140 → recall-first 0.074 → union 0.041). The union's collateral (0.121) stays far below
  0.655. It still fails the threshold, and the union's within-scope recall (0.947, 252/266) means most of its remaining
  misses are pool misses.
* **Finding A is not supported** at S0.
* Over-linking costs utility unevenly: Llama predicts 1.4–1.85× as many links as the reference, which costs about 10 points
  of collateral relative to Qwen.

## 5. Error audit (21 errors, `random.Random(0)` from the union of Qwen and Llama recall-first errors)

**Missed links (14 sampled of 128):**

| Category | n | Example |
|---|---|---|
| Literal fact missed | 6 | "Team's default branch is `develop`…" not linked to the default-branch record; long verbatim life-philosophy quotes (2); monitoring URLs (2); "book club" |
| Outside candidate pool (root restated) | 3 | sw_003:s3 "Current infrastructure: Velturis Edge" (deploy_target is a session-0 fact) |
| Multi-fact claim | 3 | "Partner is named James; … dairy-free pasta" linked to partner only; "test command … (depends on Tarvex Verify)" |
| Reference-mapping artifact | 2 | "synthari launch" contains the framework name; "Taehyun Kim" is both approval authority and report recipient |
| Paraphrase / dependency inference / segmentation | 0 | – |

**False positives (7 sampled of 477):**

| Category | n | Example |
|---|---|---|
| Reference-mapping artifact (the model's link is plausibly correct) | 4 | "Subscribes to Kelvimeal" vs value "meal kit (Kelvimeal)"; "May 23, 2025" vs "2025 May 23"; "weekly on Tuesdays"; a paraphrased error log |
| Rule / future-value record linked | 1 | a claim restating "if the auth provider changes …" linked to the token-format record |
| Related but unstated | 1 | a school claim linked to the financial-goal record |
| Unrelated | 1 | a release-cadence claim linked to the test-coverage record |

Reading: most model misses are literal facts sitting in long claims or multi-fact claims, not paraphrases. Several "false
positives" are links the conservative string-matching reference itself misses. **Precision against the reference is
therefore a lower bound.** This is the main caveat on the precision column.

## 6. Limitations

20 episodes, one note writer (Codex), two small local extractors, one fixed prompt. The reference is value matching (it
misses formatted or partial values). The candidate pool was session-local by design, which the source-scope experiment
relaxes.
