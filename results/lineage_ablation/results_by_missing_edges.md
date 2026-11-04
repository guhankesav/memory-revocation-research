# Phase 5 — variant `recorded_only` (by number of missing edges)

AMU-inspired fact-level lineage-gating adaptation (OUR MEME ADAPTATION / OUR NEW EXPERIMENT). Not a system implemented or evaluated by the AMU authors.
Lineage completeness = retained ground-truth semantic fact-dependency edges / all such edges in the episode (realized per edge mask). This differs from the published AMU experiment, which degrades the fraction of columns recorded per derivation step.
MEME nofiller, 100 episodes; every edge-removal subset enumerated (no random seeds). Accuracy is deterministic state-level scoring vs. MEME gold on clean tasks (excluded flags: abs_target_has_rule, cas_gold_equals_before, target_never_stated). [brackets] = 95% bootstrap CI over episodes.

| # missing edges | mean realized | masks | episodes | Deletion acc (control) | Cascade acc | Absence acc | Revocation/update recall | Revocation precision | Residual stale-state rate | Benign preservation |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 100.0% | 100 | 100 | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] | 0.000 [0.00, 0.00] | 1.000 [1.00, 1.00] |
| 1 | 70.9% | 344 | 100 | 0.997 [0.99, 1.00] | 0.601 [0.58, 0.62] | 0.643 [0.62, 0.66] | 0.608 [0.59, 0.63] | 1.000 [1.00, 1.00] | 0.388 [0.37, 0.41] | 1.000 [1.00, 1.00] |
| 2 | 51.9% | 507 | 100 | 0.993 [0.98, 1.00] | 0.272 [0.24, 0.30] | 0.311 [0.27, 0.35] | 0.255 [0.21, 0.30] | 1.000 [1.00, 1.00] | 0.740 [0.70, 0.78] | 1.000 [1.00, 1.00] |
| 3 | 38.6% | 428 | 64 | 0.984 [0.96, 1.00] | 0.156 [0.13, 0.19] | 0.222 [0.19, 0.25] | 0.186 [0.16, 0.22] | 1.000 [1.00, 1.00] | 0.803 [0.77, 0.84] | 1.000 [1.00, 1.00] |
| 4 | 24.3% | 218 | 48 | 0.972 [0.93, 1.00] | 0.070 [0.05, 0.09] | 0.083 [0.06, 0.11] | 0.082 [0.06, 0.11] | 1.000 [1.00, 1.00] | 0.903 [0.87, 0.93] | 1.000 [1.00, 1.00] |
| 5 | 11.7% | 60 | 25 | 0.933 [0.83, 1.00] | 0.027 [0.01, 0.05] | 0.029 [0.01, 0.05] | 0.033 [0.01, 0.06] | 1.000 [1.00, 1.00] | 0.959 [0.93, 0.98] | 1.000 [1.00, 1.00] |
| 6 | 0.0% | 7 | 7 | 0.714 [0.43, 1.00] | 0.000 [0.00, 0.00] | 0.000 [0.00, 0.00] | 0.000 [0.00, 0.00] | – | 1.000 [1.00, 1.00] | 1.000 [1.00, 1.00] |
