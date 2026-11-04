# Phase 5 — incomplete semantic lineage, variant `recorded_only` (by realized completeness)

AMU-inspired fact-level lineage-gating adaptation (OUR MEME ADAPTATION / OUR NEW EXPERIMENT). Not a system implemented or evaluated by the AMU authors.
Lineage completeness = retained ground-truth semantic fact-dependency edges / all such edges in the episode (realized per edge mask). This differs from the published AMU experiment, which degrades the fraction of columns recorded per derivation step.
MEME nofiller, 100 episodes; every edge-removal subset enumerated (no random seeds). Accuracy is deterministic state-level scoring vs. MEME gold on clean tasks (excluded flags: abs_target_has_rule, cas_gold_equals_before, target_never_stated). [brackets] = 95% bootstrap CI over episodes.

| Lineage completeness | mean realized | masks | episodes | Deletion acc (control) | Cascade acc | Absence acc | Revocation/update recall | Revocation precision | Residual stale-state rate | Benign preservation |
|---|---|---|---|---|---|---|---|---|---|---|
| 100% | 100.0% | 100 | 100 | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 0.000 [0.00, 0.00] | 1.000 [1.00, 1.00] |
| 75-<100% | 78.6% | 224 | 48 | 0.993 [0.98, 1.00] | 0.674 [0.66, 0.69] | 0.711 [0.69, 0.73] | 0.707 [0.70, 0.72] | 1.000 [1.00, 1.00] | 0.286 [0.27, 0.30] | 1.000 [1.00, 1.00] |
| 50-<75% | 56.4% | 683 | 100 | 0.991 [0.98, 1.00] | 0.439 [0.42, 0.45] | 0.478 [0.46, 0.49] | 0.481 [0.47, 0.49] | 1.000 [1.00, 1.00] | 0.513 [0.50, 0.52] | 1.000 [1.00, 1.00] |
| 25-<50% | 34.4% | 425 | 64 | 0.979 [0.95, 1.00] | 0.181 [0.17, 0.19] | 0.236 [0.22, 0.25] | 0.225 [0.21, 0.23] | 1.000 [1.00, 1.00] | 0.765 [0.75, 0.78] | 1.000 [1.00, 1.00] |
| >0-<25% | 18.9% | 132 | 25 | 0.933 [0.83, 1.00] | 0.101 [0.09, 0.11] | 0.094 [0.08, 0.10] | 0.119 [0.12, 0.12] | 1.000 [1.00, 1.00] | 0.873 [0.86, 0.88] | 1.000 [1.00, 1.00] |
| 0% | 0.0% | 100 | 100 | 0.980 [0.95, 1.00] | 0.000 [0.00, 0.00] | 0.000 [0.00, 0.00] | 0.000 [0.00, 0.00] | – | 0.993 [0.98, 1.00] | 1.000 [1.00, 1.00] |
