# Learned claim→fact provenance extraction: results

Agreement with the **controlled reference provenance mapping** (frozen Part 1 `parents`, built by controlled value matching), evaluated at the (claim, entity) level; predicted source records are mapped to their entity. Revocation metrics use the frozen Part 1 evaluation unchanged (strict matcher; 121 stale / 174 valid fact mentions). Exploratory local open models; not official MEME results.

## 1. Extraction quality (298 reference links; 266 reachable inside the same-session candidate pool)

| Extractor | Predicted links | TP | FN | FP | Recall | Precision | F1 | Stale-link recall | Recall ≥ 0.96? |
|---|---|---|---|---|---|---|---|---|---|
| Ideal fine (reference) | 298 | 298 | 0 | 0 | 1.000 | 1.000 | 1.000 | 1.000 (127) | YES |
| Pool-restricted reference (ceiling) | 266 | 266 | 32 | 0 | 0.893 | 1.000 | 0.943 | 0.811 (127) | NO |
| Lexical pool baseline | 330 | 266 | 32 | 64 | 0.893 | 0.806 | 0.847 | 0.811 (127) | NO |
| Qwen strict | 350 | 220 | 78 | 130 | 0.738 | 0.629 | 0.679 | 0.669 (127) | NO |
| Qwen recall-first | 393 | 234 | 64 | 159 | 0.785 | 0.595 | 0.677 | 0.724 (127) | NO |
| Llama strict | 466 | 225 | 73 | 241 | 0.755 | 0.483 | 0.589 | 0.685 (127) | NO |
| Llama recall-first | 552 | 234 | 64 | 318 | 0.785 | 0.424 | 0.551 | 0.740 (127) | NO |
| Union-recall | 597 | 252 | 46 | 345 | 0.846 | 0.422 | 0.563 | 0.780 (127) | NO |

## 2. Revocation outcome (frozen evaluation, predicted graph plugged in)

| Provenance graph | Residual stale rate [95% CI] | Stale visible | Collateral loss | Valid hidden | Benign preservation [95% CI] | Valid lost per stale removed | Links |
|---|---|---|---|---|---|---|---|
| Ideal fine (reference) | 0.008 [0.00, 0.03] | 1/121 | 0.040 | 7/174 | 0.960 [0.93, 0.99] | 0.06 | 298 |
| Pool-restricted reference (ceiling) | 0.050 [0.01, 0.10] | 6/121 | 0.029 | 5/174 | 0.971 [0.95, 0.99] | 0.04 | 266 |
| Lexical pool baseline | 0.050 [0.01, 0.10] | 6/121 | 0.029 | 5/174 | 0.971 [0.95, 0.99] | 0.04 | 330 |
| Qwen strict | 0.140 [0.08, 0.21] | 17/121 | 0.023 | 4/174 | 0.977 [0.96, 0.99] | 0.04 | 350 |
| Qwen recall-first | 0.074 [0.03, 0.12] | 9/121 | 0.023 | 4/174 | 0.977 [0.96, 0.99] | 0.04 | 393 |
| Llama strict | 0.124 [0.07, 0.18] | 15/121 | 0.098 | 17/174 | 0.902 [0.86, 0.94] | 0.16 | 466 |
| Llama recall-first | 0.050 [0.02, 0.09] | 6/121 | 0.121 | 21/174 | 0.879 [0.83, 0.92] | 0.18 | 552 |
| Union-recall | 0.041 [0.01, 0.07] | 5/121 | 0.121 | 21/174 | 0.879 [0.83, 0.92] | 0.18 | 597 |
| Coarse whole-note (session) | 0.008 | 1/121 | 0.655 | 114/174 | 0.345 | 0.95 | 80 |

## 3. Parse diagnostics (parsing only; no content repair)

```
{
 "qwen": {
  "bad_notes": [],
  "links_DIRECT": 352,
  "links_POSSIBLE": 45,
  "claim_key_missing": 9
 },
 "llama": {
  "bad_notes": [],
  "links_DIRECT": 471,
  "links_POSSIBLE": 97,
  "claim_key_missing": 2
 }
}
```
