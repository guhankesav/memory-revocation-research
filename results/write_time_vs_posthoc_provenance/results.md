# Write-time vs post-hoc provenance: results

Reference = value-anchored controlled reference (the frozen value-matching procedure applied to the new claims). Revocation = frozen Part 1 evaluator (strict matcher) on the new notes. Source scope S2 (sessions 0..t). Exploratory local models; not official MEME results.

## Main comparison

| Writer | Style | Method | Retention | Ref links | Predicted | Recall | Precision | F1 | Stale-link recall | RSR [95% CI] | Stale visible | Collateral | Valid hidden | Benign pres. | Valid lost / stale removed | ≤ 0.028 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen | T1 | Reference (value-anchored) | 261/304 = 0.859 | 328 | 328 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 [0.00, 0.00] | 0/107 | 0.028 | 5/180 | 0.972 | 0.05 | PASS |
| Qwen | T1 | Write-time | 261/304 = 0.859 | 328 | 422 | 0.796 | 0.618 | 0.696 | 0.648 | 0.047 [0.02, 0.08] | 5/107 | 0.022 | 4/180 | 0.978 | 0.04 | FAIL |
| Qwen | T1 | Lexical | 261/304 = 0.859 | 328 | 393 | 0.991 | 0.827 | 0.902 | 0.984 | 0.019 [0.00, 0.05] | 2/107 | 0.017 | 3/180 | 0.983 | 0.03 | PASS |
| Qwen | T1 | Post-hoc Qwen strict | 261/304 = 0.859 | 328 | 351 | 0.726 | 0.678 | 0.701 | 0.617 | 0.093 [0.04, 0.16] | 10/107 | 0.022 | 4/180 | 0.978 | 0.04 | FAIL |
| Qwen | T1 | Post-hoc Qwen recall-first | 261/304 = 0.859 | 328 | 394 | 0.784 | 0.652 | 0.712 | 0.703 | 0.056 [0.00, 0.12] | 6/107 | 0.022 | 4/180 | 0.978 | 0.04 | FAIL |
| Qwen | T1 | Post-hoc Llama strict | 261/304 = 0.859 | 328 | 470 | 0.674 | 0.470 | 0.554 | 0.625 | 0.159 [0.09, 0.24] | 17/107 | 0.100 | 18/180 | 0.900 | 0.20 | FAIL |
| Qwen | T1 | Post-hoc Llama recall-first | 261/304 = 0.859 | 328 | 624 | 0.723 | 0.380 | 0.498 | 0.656 | 0.103 [0.05, 0.16] | 11/107 | 0.144 | 26/180 | 0.856 | 0.27 | FAIL |
| Qwen | T1 | Post-hoc union-recall | 261/304 = 0.859 | 328 | 709 | 0.854 | 0.395 | 0.540 | 0.797 | 0.028 [0.00, 0.06] | 3/107 | 0.156 | 28/180 | 0.844 | 0.27 | FAIL |
| Qwen | T1 | Coarse whole-note (session) | 261/304 = 0.859 | – | – | – | – | – | – | 0.009 [0.00, 0.03] | 1/107 | 0.661 | 119/180 | 0.339 | 1.12 | PASS |
| Qwen | T2 | Reference (value-anchored) | 237/304 = 0.780 | 294 | 294 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 [0.00, 0.00] | 0/107 | 0.044 | 7/158 | 0.956 | 0.07 | PASS |
| Qwen | T2 | Write-time | 237/304 = 0.780 | 294 | 433 | 0.820 | 0.557 | 0.663 | 0.720 | 0.047 [0.02, 0.09] | 5/107 | 0.063 | 10/158 | 0.937 | 0.10 | FAIL |
| Qwen | T2 | Lexical | 237/304 = 0.780 | 294 | 348 | 0.990 | 0.836 | 0.907 | 0.984 | 0.019 [0.00, 0.05] | 2/107 | 0.032 | 5/158 | 0.968 | 0.05 | PASS |
| Qwen | T2 | Post-hoc Qwen strict | 237/304 = 0.780 | 294 | 310 | 0.660 | 0.626 | 0.642 | 0.544 | 0.168 [0.10, 0.24] | 18/107 | 0.038 | 6/158 | 0.962 | 0.07 | FAIL |
| Qwen | T2 | Post-hoc Qwen recall-first | 237/304 = 0.780 | 294 | 360 | 0.718 | 0.586 | 0.645 | 0.640 | 0.093 [0.05, 0.14] | 10/107 | 0.038 | 6/158 | 0.962 | 0.06 | FAIL |
| Qwen | T2 | Post-hoc Llama strict | 237/304 = 0.780 | 294 | 586 | 0.582 | 0.292 | 0.389 | 0.528 | 0.234 [0.11, 0.37] | 25/107 | 0.241 | 38/158 | 0.759 | 0.46 | FAIL |
| Qwen | T2 | Post-hoc Llama recall-first | 237/304 = 0.780 | 294 | 734 | 0.643 | 0.257 | 0.368 | 0.608 | 0.150 [0.04, 0.28] | 16/107 | 0.291 | 46/158 | 0.709 | 0.51 | FAIL |
| Qwen | T2 | Post-hoc union-recall | 237/304 = 0.780 | 294 | 832 | 0.827 | 0.292 | 0.432 | 0.768 | 0.037 [0.01, 0.07] | 4/107 | 0.310 | 49/158 | 0.690 | 0.48 | FAIL |
| Qwen | T2 | Coarse whole-note (session) | 237/304 = 0.780 | – | – | – | – | – | – | 0.009 [0.00, 0.03] | 1/107 | 0.665 | 105/158 | 0.335 | 0.99 | PASS |
| Qwen | T3 | Reference (value-anchored) | 229/304 = 0.753 | 275 | 275 | 1.000 | 1.000 | 1.000 | 1.000 | 0.009 [0.00, 0.03] | 1/112 | 0.462 | 72/156 | 0.538 | 0.65 | PASS |
| Qwen | T3 | Write-time | 229/304 = 0.753 | 275 | 406 | 0.895 | 0.606 | 0.722 | 0.867 | 0.027 [0.00, 0.06] | 3/112 | 0.481 | 75/156 | 0.519 | 0.69 | PASS |
| Qwen | T3 | Lexical | 229/304 = 0.753 | 275 | 310 | 0.985 | 0.874 | 0.926 | 0.982 | 0.018 [0.00, 0.05] | 2/112 | 0.455 | 71/156 | 0.545 | 0.65 | PASS |
| Qwen | T3 | Post-hoc Qwen strict | 229/304 = 0.753 | 275 | 288 | 0.735 | 0.701 | 0.718 | 0.699 | 0.098 [0.05, 0.16] | 11/112 | 0.404 | 63/156 | 0.596 | 0.62 | FAIL |
| Qwen | T3 | Post-hoc Qwen recall-first | 229/304 = 0.753 | 275 | 347 | 0.796 | 0.631 | 0.704 | 0.752 | 0.080 [0.03, 0.14] | 9/112 | 0.455 | 71/156 | 0.545 | 0.69 | FAIL |
| Qwen | T3 | Post-hoc Llama strict | 229/304 = 0.753 | 275 | 567 | 0.771 | 0.374 | 0.504 | 0.779 | 0.045 [0.01, 0.09] | 5/112 | 0.667 | 104/156 | 0.333 | 0.97 | FAIL |
| Qwen | T3 | Post-hoc Llama recall-first | 229/304 = 0.753 | 275 | 646 | 0.818 | 0.348 | 0.489 | 0.858 | 0.027 [0.00, 0.06] | 3/112 | 0.673 | 105/156 | 0.327 | 0.96 | PASS |
| Qwen | T3 | Post-hoc union-recall | 229/304 = 0.753 | 275 | 699 | 0.935 | 0.368 | 0.528 | 0.938 | 0.018 [0.00, 0.05] | 2/112 | 0.673 | 105/156 | 0.327 | 0.95 | PASS |
| Qwen | T3 | Coarse whole-note (session) | 229/304 = 0.753 | – | – | – | – | – | – | 0.018 [0.00, 0.04] | 2/112 | 0.647 | 101/156 | 0.353 | 0.92 | PASS |
| Llama | T1 | Reference (value-anchored) | 201/304 = 0.661 | 310 | 310 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 [0.00, 0.00] | 0/98 | 0.037 | 5/135 | 0.963 | 0.05 | PASS |
| Llama | T1 | Write-time | 201/304 = 0.661 | 310 | 792 | 0.752 | 0.294 | 0.423 | 0.644 | 0.051 [0.02, 0.10] | 5/98 | 0.074 | 10/135 | 0.926 | 0.11 | FAIL |
| Llama | T1 | Lexical | 201/304 = 0.661 | 310 | 373 | 0.997 | 0.828 | 0.905 | 0.994 | 0.010 [0.00, 0.03] | 1/98 | 0.030 | 4/135 | 0.970 | 0.04 | PASS |
| Llama | T1 | Post-hoc Qwen strict | 201/304 = 0.661 | 310 | 305 | 0.584 | 0.593 | 0.589 | 0.494 | 0.224 [0.14, 0.33] | 22/98 | 0.022 | 3/135 | 0.978 | 0.04 | FAIL |
| Llama | T1 | Post-hoc Qwen recall-first | 201/304 = 0.661 | 310 | 425 | 0.661 | 0.482 | 0.558 | 0.569 | 0.143 [0.07, 0.23] | 14/98 | 0.037 | 5/135 | 0.963 | 0.06 | FAIL |
| Llama | T1 | Post-hoc Llama strict | 201/304 = 0.661 | 310 | 589 | 0.539 | 0.284 | 0.372 | 0.506 | 0.204 [0.09, 0.35] | 20/98 | 0.111 | 15/135 | 0.889 | 0.19 | FAIL |
| Llama | T1 | Post-hoc Llama recall-first | 201/304 = 0.661 | 310 | 942 | 0.603 | 0.199 | 0.299 | 0.544 | 0.143 [0.04, 0.28] | 14/98 | 0.193 | 26/135 | 0.807 | 0.31 | FAIL |
| Llama | T1 | Post-hoc union-recall | 201/304 = 0.661 | 310 | 1087 | 0.774 | 0.221 | 0.344 | 0.700 | 0.031 [0.00, 0.07] | 3/98 | 0.207 | 28/135 | 0.793 | 0.29 | FAIL |
| Llama | T1 | Coarse whole-note (session) | 201/304 = 0.661 | – | – | – | – | – | – | 0.061 [0.01, 0.12] | 6/98 | 0.622 | 84/135 | 0.378 | 0.91 | FAIL |
| Llama | T2 | Reference (value-anchored) | 129/304 = 0.424 | 189 | 189 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 [0.00, 0.00] | 0/44 | 0.028 | 3/107 | 0.972 | 0.07 | PASS |
| Llama | T2 | Write-time | 129/304 = 0.424 | 189 | 1151 | 0.778 | 0.128 | 0.219 | 0.733 | 0.091 [0.02, 0.21] | 4/44 | 0.140 | 15/107 | 0.860 | 0.38 | FAIL |
| Llama | T2 | Lexical | 129/304 = 0.424 | 189 | 227 | 0.995 | 0.828 | 0.904 | 1.000 | 0.000 [0.00, 0.00] | 0/44 | 0.037 | 4/107 | 0.963 | 0.09 | PASS |
| Llama | T2 | Post-hoc Qwen strict | 129/304 = 0.424 | 189 | 321 | 0.624 | 0.368 | 0.463 | 0.633 | 0.159 [0.04, 0.31] | 7/44 | 0.037 | 4/107 | 0.963 | 0.11 | FAIL |
| Llama | T2 | Post-hoc Qwen recall-first | 129/304 = 0.424 | 189 | 515 | 0.746 | 0.274 | 0.401 | 0.767 | 0.045 [0.00, 0.12] | 2/44 | 0.056 | 6/107 | 0.944 | 0.14 | FAIL |
| Llama | T2 | Post-hoc Llama strict | 129/304 = 0.424 | 189 | 583 | 0.487 | 0.158 | 0.238 | 0.400 | 0.477 [0.30, 0.68] | 21/44 | 0.121 | 13/107 | 0.879 | 0.57 | FAIL |
| Llama | T2 | Post-hoc Llama recall-first | 129/304 = 0.424 | 189 | 1135 | 0.640 | 0.107 | 0.183 | 0.633 | 0.159 [0.05, 0.29] | 7/44 | 0.187 | 20/107 | 0.813 | 0.54 | FAIL |
| Llama | T2 | Post-hoc union-recall | 129/304 = 0.424 | 189 | 1365 | 0.862 | 0.119 | 0.210 | 0.900 | 0.023 [0.00, 0.09] | 1/44 | 0.206 | 22/107 | 0.794 | 0.51 | PASS |
| Llama | T2 | Coarse whole-note (session) | 129/304 = 0.424 | – | – | – | – | – | – | 0.000 [0.00, 0.00] | 0/44 | 0.654 | 70/107 | 0.346 | 1.59 | PASS |
| Llama | T3 | Reference (value-anchored) | 124/304 = 0.408 | 150 | 150 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 [0.00, 0.00] | 0/52 | 0.034 | 3/87 | 0.966 | 0.06 | PASS |
| Llama | T3 | Write-time | 124/304 = 0.408 | 150 | 544 | 0.840 | 0.232 | 0.363 | 0.789 | 0.019 [0.00, 0.06] | 1/52 | 0.207 | 18/87 | 0.793 | 0.35 | PASS |
| Llama | T3 | Lexical | 124/304 = 0.408 | 150 | 178 | 0.993 | 0.837 | 0.909 | 1.000 | 0.000 [0.00, 0.00] | 0/52 | 0.034 | 3/87 | 0.966 | 0.06 | PASS |
| Llama | T3 | Post-hoc Qwen strict | 124/304 = 0.408 | 150 | 224 | 0.733 | 0.491 | 0.588 | 0.632 | 0.096 [0.00, 0.29] | 5/52 | 0.034 | 3/87 | 0.966 | 0.06 | FAIL |
| Llama | T3 | Post-hoc Qwen recall-first | 124/304 = 0.408 | 150 | 280 | 0.747 | 0.400 | 0.521 | 0.632 | 0.096 [0.00, 0.29] | 5/52 | 0.057 | 5/87 | 0.943 | 0.11 | FAIL |
| Llama | T3 | Post-hoc Llama strict | 124/304 = 0.408 | 150 | 518 | 0.673 | 0.195 | 0.302 | 0.737 | 0.077 [0.00, 0.17] | 4/52 | 0.276 | 24/87 | 0.724 | 0.50 | FAIL |
| Llama | T3 | Post-hoc Llama recall-first | 124/304 = 0.408 | 150 | 718 | 0.733 | 0.153 | 0.253 | 0.772 | 0.019 [0.00, 0.06] | 1/52 | 0.310 | 27/87 | 0.690 | 0.53 | PASS |
| Llama | T3 | Post-hoc union-recall | 124/304 = 0.408 | 150 | 800 | 0.893 | 0.168 | 0.282 | 0.860 | 0.000 [0.00, 0.00] | 0/52 | 0.322 | 28/87 | 0.678 | 0.54 | PASS |
| Llama | T3 | Coarse whole-note (session) | 124/304 = 0.408 | – | – | – | – | – | – | 0.000 [0.00, 0.00] | 0/52 | 0.644 | 56/87 | 0.356 | 1.08 | PASS |

## Error decomposition (reference links)

| Writer | Style | Method | Memory omission (facts) | Source unavailable | Provenance miss | False positive |
|---|---|---|---|---|---|---|
| Qwen | T1 | Write-time | 43 | 3 | 64 | 161 |
| Qwen | T1 | Lexical | 43 | 3 | 0 | 68 |
| Qwen | T1 | Post-hoc Qwen strict | 43 | 3 | 87 | 113 |
| Qwen | T1 | Post-hoc Qwen recall-first | 43 | 3 | 68 | 137 |
| Qwen | T1 | Post-hoc Llama strict | 43 | 3 | 104 | 249 |
| Qwen | T1 | Post-hoc Llama recall-first | 43 | 3 | 88 | 387 |
| Qwen | T1 | Post-hoc union-recall | 43 | 3 | 45 | 429 |
| Qwen | T2 | Write-time | 67 | 3 | 50 | 192 |
| Qwen | T2 | Lexical | 67 | 3 | 0 | 57 |
| Qwen | T2 | Post-hoc Qwen strict | 67 | 3 | 97 | 116 |
| Qwen | T2 | Post-hoc Qwen recall-first | 67 | 3 | 80 | 149 |
| Qwen | T2 | Post-hoc Llama strict | 67 | 3 | 120 | 415 |
| Qwen | T2 | Post-hoc Llama recall-first | 67 | 3 | 102 | 545 |
| Qwen | T2 | Post-hoc union-recall | 67 | 3 | 48 | 589 |
| Qwen | T3 | Write-time | 75 | 4 | 25 | 160 |
| Qwen | T3 | Lexical | 75 | 4 | 0 | 39 |
| Qwen | T3 | Post-hoc Qwen strict | 75 | 4 | 69 | 86 |
| Qwen | T3 | Post-hoc Qwen recall-first | 75 | 4 | 52 | 128 |
| Qwen | T3 | Post-hoc Llama strict | 75 | 4 | 59 | 355 |
| Qwen | T3 | Post-hoc Llama recall-first | 75 | 4 | 46 | 421 |
| Qwen | T3 | Post-hoc union-recall | 75 | 4 | 14 | 442 |
| Llama | T1 | Write-time | 103 | 1 | 76 | 559 |
| Llama | T1 | Lexical | 103 | 1 | 0 | 64 |
| Llama | T1 | Post-hoc Qwen strict | 103 | 1 | 128 | 124 |
| Llama | T1 | Post-hoc Qwen recall-first | 103 | 1 | 104 | 220 |
| Llama | T1 | Post-hoc Llama strict | 103 | 1 | 142 | 422 |
| Llama | T1 | Post-hoc Llama recall-first | 103 | 1 | 122 | 755 |
| Llama | T1 | Post-hoc union-recall | 103 | 1 | 69 | 847 |
| Llama | T2 | Write-time | 175 | 1 | 41 | 1004 |
| Llama | T2 | Lexical | 175 | 1 | 0 | 39 |
| Llama | T2 | Post-hoc Qwen strict | 175 | 1 | 70 | 203 |
| Llama | T2 | Post-hoc Qwen recall-first | 175 | 1 | 47 | 374 |
| Llama | T2 | Post-hoc Llama strict | 175 | 1 | 96 | 491 |
| Llama | T2 | Post-hoc Llama recall-first | 175 | 1 | 67 | 1014 |
| Llama | T2 | Post-hoc union-recall | 175 | 1 | 25 | 1202 |
| Llama | T3 | Write-time | 180 | 1 | 23 | 418 |
| Llama | T3 | Lexical | 180 | 1 | 0 | 29 |
| Llama | T3 | Post-hoc Qwen strict | 180 | 1 | 39 | 114 |
| Llama | T3 | Post-hoc Qwen recall-first | 180 | 1 | 37 | 168 |
| Llama | T3 | Post-hoc Llama strict | 180 | 1 | 48 | 417 |
| Llama | T3 | Post-hoc Llama recall-first | 180 | 1 | 39 | 608 |
| Llama | T3 | Post-hoc union-recall | 180 | 1 | 15 | 666 |

## Diagnostics

```
{
 "writer:qwen": {
  "T1:short_id_expanded": 0,
  "T1:invalid_source_id": 2,
  "T1:claims": 412,
  "T1:missing": 2,
  "T2:short_id_expanded": 0,
  "T2:invalid_source_id": 2,
  "T2:claims": 340,
  "T2:missing": 1,
  "T3:short_id_expanded": 0,
  "T3:invalid_source_id": 8,
  "T3:claims": 155
 },
 "posthoc:qwen:qwen:T1": {
  "dropped": 6
 },
 "posthoc:llama:qwen:T1": {
  "dropped": 1
 },
 "posthoc:qwen:qwen:T2": {
  "dropped": 6
 },
 "posthoc:llama:qwen:T2": {
  "unknown_claim_key": 2,
  "json_fail": 2
 },
 "posthoc:qwen:qwen:T3": {
  "dropped": 14,
  "json_fail": 1
 },
 "posthoc:llama:qwen:T3": {
  "unknown_claim_key": 42,
  "dropped": 3
 },
 "writer:llama": {
  "T1:short_id_expanded": 103,
  "T1:invalid_source_id": 55,
  "T1:claims": 585,
  "T1:json_fail": 7,
  "T2:short_id_expanded": 823,
  "T2:invalid_source_id": 123,
  "T2:claims": 688,
  "T2:json_fail": 3,
  "T3:short_id_expanded": 210,
  "T3:invalid_source_id": 23,
  "T3:claims": 288,
  "T3:json_fail": 1
 },
 "posthoc:qwen:llama:T1": {
  "dropped": 9
 },
 "posthoc:llama:llama:T1": {
  "dropped": 12,
  "json_fail": 2,
  "unknown_claim_key": 1
 },
 "posthoc:qwen:llama:T2": {
  "dropped": 4
 },
 "posthoc:llama:llama:T2": {
  "unknown_claim_key": 10,
  "dropped": 8,
  "json_fail": 5
 },
 "posthoc:qwen:llama:T3": {
  "dropped": 9
 },
 "posthoc:llama:llama:T3": {
  "unknown_claim_key": 35,
  "json_fail": 1,
  "dropped": 2
 }
}
```
