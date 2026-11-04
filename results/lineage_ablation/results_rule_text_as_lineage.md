# Phase 5 — secondary variant `rule_text_as_lineage` (rule text also triggers recomputation)

AMU-inspired fact-level lineage-gating adaptation (OUR MEME ADAPTATION / OUR NEW EXPERIMENT). Not a system implemented or evaluated by the AMU authors.
Lineage completeness = retained ground-truth semantic fact-dependency edges / all such edges in the episode (realized per edge mask). This differs from the published AMU experiment, which degrades the fraction of columns recorded per derivation step.
MEME nofiller, 100 episodes; every edge-removal subset enumerated (no random seeds). Accuracy is deterministic state-level scoring vs. MEME gold on clean tasks (excluded flags: abs_target_has_rule, cas_gold_equals_before, target_never_stated). [brackets] = 95% bootstrap CI over episodes.

| Lineage completeness | mean realized | masks | episodes | Deletion acc (control) | Cascade acc | Absence acc | Revocation/update recall | Revocation precision | Residual stale-state rate | Benign preservation |
|---|---|---|---|---|---|---|---|---|---|---|
| 100% | 100.0% | 100 | 100 | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 0.000 [0.00, 0.00] | 1.000 [1.00, 1.00] |
| 75-<100% | 78.6% | 224 | 48 | 0.997 [0.99, 1.00] | 1.000 [1.00, 1.00] | 0.744 [0.73, 0.76] | 0.908 [0.90, 0.92] | 1.000 [1.00, 1.00] | 0.091 [0.08, 0.10] | 1.000 [1.00, 1.00] |
| 50-<75% | 56.4% | 683 | 100 | 0.996 [0.99, 1.00] | 1.000 [1.00, 1.00] | 0.509 [0.49, 0.53] | 0.811 [0.80, 0.83] | 1.000 [1.00, 1.00] | 0.189 [0.17, 0.20] | 1.000 [1.00, 1.00] |
| 25-<50% | 34.4% | 425 | 64 | 0.990 [0.97, 1.00] | 1.000 [1.00, 1.00] | 0.279 [0.25, 0.31] | 0.767 [0.74, 0.79] | 1.000 [1.00, 1.00] | 0.232 [0.20, 0.26] | 1.000 [1.00, 1.00] |
| >0-<25% | 18.9% | 132 | 25 | 0.967 [0.90, 1.00] | 1.000 [1.00, 1.00] | 0.142 [0.12, 0.17] | 0.630 [0.60, 0.65] | 1.000 [1.00, 1.00] | 0.364 [0.33, 0.39] | 1.000 [1.00, 1.00] |
| 0% | 0.0% | 100 | 100 | 0.990 [0.97, 1.00] | 1.000 [1.00, 1.00] | 0.000 [0.00, 0.00] | 0.610 [0.58, 0.64] | 1.000 [1.00, 1.00] | 0.388 [0.36, 0.41] | 1.000 [1.00, 1.00] |
