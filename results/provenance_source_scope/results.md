# Provenance source scope: results

Reference = controlled reference provenance mapping (298 claim→entity links). Revocation metrics = frozen Part 1 evaluation (121 stale / 174 valid fact mentions). Security threshold = frozen RSR ≤ 0.028. Exploratory local models; deterministic scoring; not official MEME results.

## 1. Scope coverage and perfect-extractor ceilings (no models)

| Scope | Facts/note mean / median / max | Claim–fact pairs | Prompt chars | Reachable | Coverage | Ceiling RSR | Ceiling collateral | Ceiling benign pres. | ≤ 0.028 |
|---|---|---|---|---|---|---|---|---|---|
| S0 current session | 4.8 / 4.0 / 10 | 2,103 | 2469 | 266 | 0.893 | 6/121 = 0.050 | 5/174 = 0.029 | 0.971 | FAIL |
| S1 + previous session | 8.0 / 8.0 / 14 | 3,398 | 2859 | 274 | 0.919 | 5/121 = 0.041 | 5/174 = 0.029 | 0.971 | FAIL |
| S2 all prior history | 11.4 / 10.0 / 24 | 5,025 | 3276 | 294 | 0.987 | 3/121 = 0.025 | 5/174 = 0.029 | 0.971 | PASS |
| S3 full episode (diagnostic) | 23.1 / 23.5 / 28 | 9,450 | 5375 | 298 | 1.000 | 1/121 = 0.008 | 7/174 = 0.040 | 0.960 | PASS |
| bm25-R4 | 8.3 / 8.0 / 17 | 3,608 | 2882 | 289 | 0.970 | 3/121 = 0.025 | 5/174 = 0.029 | 0.971 | PASS |
| S2 → BM25 top-8 per claim | 10.2 / 10.0 / 20 | 4,454 | 3114 | 294 | 0.987 | 3/121 = 0.025 | 5/174 = 0.029 | 0.971 | PASS |
| bm25-R16 | 11.4 / 10.0 / 24 | 5,025 | 3276 | 294 | 0.987 | 3/121 = 0.025 | 5/174 = 0.029 | 0.971 | PASS |
| embed-R4 | 8.9 / 9.0 / 18 | 3,952 | 2974 | 291 | 0.977 | 3/121 = 0.025 | 5/174 = 0.029 | 0.971 | PASS |
| embed-R8 | 10.7 / 10.0 / 21 | 4,694 | 3185 | 294 | 0.987 | 3/121 = 0.025 | 5/174 = 0.029 | 0.971 | PASS |
| embed-R16 | 11.4 / 10.0 / 24 | 5,025 | 3276 | 294 | 0.987 | 3/121 = 0.025 | 5/174 = 0.029 | 0.971 | PASS |

## 2. Automatic extraction quality

| Scope | Extractor | Coverage | Predicted | Within-scope recall | End-to-end recall | ≥ 0.96? | Precision | F1 | Scope miss (A) | Extractor FN (B) | Extractor FP (C) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 current session | Qwen strict | 0.893 | 350 | 0.827 | 0.738 | NO | 0.629 | 0.679 | 32 | 46 | 130 |
| S0 current session | Qwen recall-first | 0.893 | 393 | 0.880 | 0.785 | NO | 0.595 | 0.677 | 32 | 32 | 159 |
| S0 current session | Llama strict | 0.893 | 466 | 0.846 | 0.755 | NO | 0.483 | 0.589 | 32 | 41 | 241 |
| S0 current session | Llama recall-first | 0.893 | 552 | 0.880 | 0.785 | NO | 0.424 | 0.551 | 32 | 32 | 318 |
| S0 current session | Union-recall | 0.893 | 597 | 0.947 | 0.846 | NO | 0.422 | 0.563 | 32 | 14 | 345 |
| S1 + previous session | Qwen strict | 0.919 | 373 | 0.799 | 0.735 | NO | 0.587 | 0.653 | 24 | 55 | 154 |
| S1 + previous session | Qwen recall-first | 0.919 | 413 | 0.818 | 0.752 | NO | 0.542 | 0.630 | 24 | 50 | 189 |
| S1 + previous session | Llama strict | 0.919 | 464 | 0.785 | 0.721 | NO | 0.463 | 0.564 | 24 | 59 | 249 |
| S1 + previous session | Llama recall-first | 0.919 | 553 | 0.850 | 0.782 | NO | 0.421 | 0.548 | 24 | 41 | 320 |
| S1 + previous session | Union-recall | 0.919 | 631 | 0.923 | 0.849 | NO | 0.401 | 0.545 | 24 | 21 | 378 |
| S2 all prior history | Qwen strict | 0.987 | 376 | 0.731 | 0.721 | NO | 0.572 | 0.638 | 4 | 79 | 161 |
| S2 all prior history | Qwen recall-first | 0.987 | 423 | 0.755 | 0.745 | NO | 0.525 | 0.616 | 4 | 72 | 201 |
| S2 all prior history | Llama strict | 0.987 | 570 | 0.684 | 0.674 | NO | 0.353 | 0.463 | 4 | 93 | 369 |
| S2 all prior history | Llama recall-first | 0.987 | 669 | 0.752 | 0.742 | NO | 0.330 | 0.457 | 4 | 73 | 448 |
| S2 all prior history | Union-recall | 0.987 | 767 | 0.895 | 0.883 | NO | 0.343 | 0.494 | 4 | 31 | 504 |
| S2 → BM25 top-8 per claim | Qwen strict | 0.987 | 380 | 0.728 | 0.718 | NO | 0.563 | 0.631 | 4 | 80 | 166 |
| S2 → BM25 top-8 per claim | Qwen recall-first | 0.987 | 420 | 0.752 | 0.742 | NO | 0.526 | 0.616 | 4 | 73 | 199 |
| S2 → BM25 top-8 per claim | Llama strict | 0.987 | 519 | 0.670 | 0.661 | NO | 0.380 | 0.482 | 4 | 97 | 322 |
| S2 → BM25 top-8 per claim | Llama recall-first | 0.987 | 630 | 0.755 | 0.745 | NO | 0.352 | 0.478 | 4 | 72 | 408 |
| S2 → BM25 top-8 per claim | Union-recall | 0.987 | 732 | 0.881 | 0.869 | NO | 0.354 | 0.503 | 4 | 35 | 473 |

## 3. Downstream revocation

| Scope | Provenance graph | RSR [95% CI] | Stale visible | Collateral | Valid hidden | Benign pres. | Valid lost / stale removed | ≤ 0.028 | Prompt tokens (mean) | Sec / note |
|---|---|---|---|---|---|---|---|---|---|---|
| reference | Ideal fine (full reference mapping) | 0.008 | 1/121 | 0.040 | 7/174 | 0.960 | 0.06 | PASS | – | – |
| reference | Coarse whole-note (session) | 0.008 | 1/121 | 0.655 | 114/174 | 0.345 | 0.95 | PASS | – | – |
| S0 current session | Qwen strict | 0.140 [0.08, 0.21] | 17/121 | 0.023 | 4/174 | 0.977 | 0.04 | FAIL | 661 | 15.5 |
| S0 current session | Qwen recall-first | 0.074 [0.03, 0.12] | 9/121 | 0.023 | 4/174 | 0.977 | 0.04 | FAIL | 661 | 15.5 |
| S0 current session | Llama strict | 0.124 [0.07, 0.18] | 15/121 | 0.098 | 17/174 | 0.902 | 0.16 | FAIL | 641 | 8.2 |
| S0 current session | Llama recall-first | 0.050 [0.02, 0.09] | 6/121 | 0.121 | 21/174 | 0.879 | 0.18 | FAIL | 641 | 8.2 |
| S0 current session | Union-recall | 0.041 [0.01, 0.07] | 5/121 | 0.121 | 21/174 | 0.879 | 0.18 | FAIL | – | – |
| S1 + previous session | Qwen strict | 0.083 [0.03, 0.14] | 10/121 | 0.023 | 4/174 | 0.977 | 0.04 | FAIL | 789 | 20.5 |
| S1 + previous session | Qwen recall-first | 0.058 [0.02, 0.10] | 7/121 | 0.029 | 5/174 | 0.971 | 0.04 | FAIL | 789 | 20.5 |
| S1 + previous session | Llama strict | 0.198 [0.13, 0.27] | 24/121 | 0.098 | 17/174 | 0.902 | 0.18 | FAIL | 762 | 10.0 |
| S1 + previous session | Llama recall-first | 0.058 [0.03, 0.10] | 7/121 | 0.121 | 21/174 | 0.879 | 0.18 | FAIL | 762 | 10.0 |
| S1 + previous session | Union-recall | 0.041 [0.01, 0.08] | 5/121 | 0.121 | 21/174 | 0.879 | 0.18 | FAIL | – | – |
| S2 all prior history | Qwen strict | 0.124 [0.07, 0.20] | 15/121 | 0.023 | 4/174 | 0.977 | 0.04 | FAIL | 927 | 21.4 |
| S2 all prior history | Qwen recall-first | 0.099 [0.05, 0.16] | 12/121 | 0.034 | 6/174 | 0.966 | 0.06 | FAIL | 927 | 21.4 |
| S2 all prior history | Llama strict | 0.157 [0.08, 0.26] | 19/121 | 0.144 | 25/174 | 0.856 | 0.25 | FAIL | 892 | 11.8 |
| S2 all prior history | Llama recall-first | 0.083 [0.04, 0.14] | 10/121 | 0.178 | 31/174 | 0.822 | 0.28 | FAIL | 892 | 11.8 |
| S2 all prior history | Union-recall | 0.041 [0.01, 0.08] | 5/121 | 0.184 | 32/174 | 0.816 | 0.28 | FAIL | – | – |
| S2 → BM25 top-8 per claim | Qwen strict | 0.140 [0.07, 0.23] | 17/121 | 0.029 | 5/174 | 0.971 | 0.05 | FAIL | 876 | 20.6 |
| S2 → BM25 top-8 per claim | Qwen recall-first | 0.066 [0.03, 0.11] | 8/121 | 0.034 | 6/174 | 0.966 | 0.05 | FAIL | 876 | 20.6 |
| S2 → BM25 top-8 per claim | Llama strict | 0.157 [0.09, 0.23] | 19/121 | 0.126 | 22/174 | 0.874 | 0.22 | FAIL | 843 | 10.1 |
| S2 → BM25 top-8 per claim | Llama recall-first | 0.083 [0.04, 0.12] | 10/121 | 0.161 | 28/174 | 0.839 | 0.25 | FAIL | 843 | 10.1 |
| S2 → BM25 top-8 per claim | Union-recall | 0.041 [0.01, 0.08] | 5/121 | 0.167 | 29/174 | 0.833 | 0.25 | FAIL | – | – |

## 4. Parse diagnostics (parsing only)

```
{
 "qwen:S0": {
  "prompt_tokens_mean": 660.9,
  "sec_mean": 15.54275
 },
 "llama:S0": {
  "prompt_tokens_mean": 641.1125,
  "sec_mean": 8.155125
 },
 "qwen:S1": {
  "invalid_record_id": 7,
  "prompt_tokens_mean": 789.2375,
  "sec_mean": 20.4935
 },
 "llama:S1": {
  "invalid_record_id": 5,
  "prompt_tokens_mean": 761.75,
  "sec_mean": 9.98025
 },
 "qwen:S2": {
  "invalid_record_id": 6,
  "prompt_tokens_mean": 927.475,
  "sec_mean": 21.419
 },
 "llama:S2": {
  "invalid_record_id": 5,
  "prompt_tokens_mean": 891.7125,
  "sec_mean": 11.8115
 },
 "qwen:bm25-R8": {
  "invalid_record_id": 6,
  "prompt_tokens_mean": 875.8625,
  "sec_mean": 20.556
 },
 "llama:bm25-R8": {
  "invalid_record_id": 9,
  "prompt_tokens_mean": 843.05,
  "sec_mean": 10.12025
 }
}
```
