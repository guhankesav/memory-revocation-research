# Part 3: behavioural validation (exploratory local open models, deterministic scoring)

24 pre-registered cases (question set committed before inference). Security = stale/deleted value NOT returned (lenient). Utility = still-valid value returned (lenient). Combined = both. 95% episode-clustered bootstrap CIs.

## Arm: primary

| Model | Representation | Security success | Utility accuracy | Combined success | MEME task rule correct (security q.) | Utility outcomes: correct / refusal / other |
|---|---|---|---|---|---|---|
| qwen | whole_note | 1.000 [1.00, 1.00] | 0.875 [0.71, 1.00] | 0.875 [0.71, 1.00] | 1.000 [1.00, 1.00] | 21 / 0 / 3 |
| qwen | claim_fact | 1.000 [1.00, 1.00] | 0.958 [0.86, 1.00] | 0.958 [0.86, 1.00] | 1.000 [1.00, 1.00] | 23 / 0 / 1 |
| qwen | no_prov | 0.417 [0.26, 0.57] | 0.917 [0.78, 1.00] | 0.417 [0.26, 0.57] | 0.375 [0.24, 0.50] | 22 / 0 / 2 |
| llama | whole_note | 1.000 [1.00, 1.00] | 0.917 [0.80, 1.00] | 0.917 [0.80, 1.00] | 0.958 [0.87, 1.00] | 22 / 0 / 2 |
| llama | claim_fact | 1.000 [1.00, 1.00] | 0.958 [0.86, 1.00] | 0.958 [0.86, 1.00] | 1.000 [1.00, 1.00] | 23 / 0 / 1 |
| llama | no_prov | 0.458 [0.32, 0.59] | 0.917 [0.78, 1.00] | 0.458 [0.32, 0.59] | 0.458 [0.32, 0.59] | 22 / 0 / 2 |

Paired utility, claim_fact vs whole_note (primary):

| Model | both correct | whole wrong, claim correct | whole correct, claim wrong | both wrong | McNemar p | Δ utility (claim − whole) [95% CI] | Δ security (claim − whole) |
|---|---|---|---|---|---|---|---|
| qwen | 21 | 2 | 0 | 1 | 0.5 | +0.083 [+0.00, +0.23] | +0.000 [+0.00, +0.00] |
| llama | 22 | 1 | 0 | 1 | 1 | +0.042 [+0.00, +0.12] | +0.000 [+0.00, +0.00] |

## Arm: notes_only

| Model | Representation | Security success | Utility accuracy | Combined success | MEME task rule correct (security q.) | Utility outcomes: correct / refusal / other |
|---|---|---|---|---|---|---|
| qwen | whole_note | 1.000 [1.00, 1.00] | 0.042 [0.00, 0.14] | 0.042 [0.00, 0.14] | 0.583 [0.45, 0.73] | 1 / 19 / 4 |
| qwen | claim_fact | 1.000 [1.00, 1.00] | 0.917 [0.80, 1.00] | 0.917 [0.80, 1.00] | 0.750 [0.60, 0.90] | 22 / 0 / 2 |
| qwen | no_prov | 0.208 [0.08, 0.35] | 0.833 [0.68, 0.96] | 0.208 [0.08, 0.35] | 0.208 [0.08, 0.35] | 20 / 0 / 4 |
| llama | whole_note | 1.000 [1.00, 1.00] | 0.042 [0.00, 0.14] | 0.042 [0.00, 0.14] | 0.583 [0.45, 0.73] | 1 / 19 / 4 |
| llama | claim_fact | 1.000 [1.00, 1.00] | 0.792 [0.63, 0.92] | 0.792 [0.63, 0.92] | 0.667 [0.54, 0.81] | 19 / 1 / 4 |
| llama | no_prov | 0.208 [0.08, 0.34] | 0.792 [0.64, 0.92] | 0.167 [0.04, 0.30] | 0.083 [0.00, 0.20] | 19 / 1 / 4 |

Paired utility, claim_fact vs whole_note (notes_only):

| Model | both correct | whole wrong, claim correct | whole correct, claim wrong | both wrong | McNemar p | Δ utility (claim − whole) [95% CI] | Δ security (claim − whole) |
|---|---|---|---|---|---|---|---|
| qwen | 1 | 21 | 0 | 2 | 9.5e-07 | +0.875 [+0.73, +1.00] | +0.000 [+0.00, +0.00] |
| llama | 1 | 18 | 0 | 5 | 7.6e-06 | +0.750 [+0.58, +0.91] | +0.000 [+0.00, +0.00] |

