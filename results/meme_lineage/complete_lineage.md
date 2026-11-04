# Phase 4 — complete-lineage oracle (AMU-inspired fact-level lineage-gating adaptation)

100 MEME nofiller episodes. Accuracy on clean tasks (flags excluded: abs_target_has_rule, cas_gold_equals_before, target_never_stated); all-task accuracy in parentheses.

| Variant / condition | Cas | Abs | Del | recall | precision | residual stale | benign pres. | false blocks | missed |
|---|---|---|---|---|---|---|---|---|---|
| recorded_only/complete | 1.000 (1.000) | 1.000 (0.923) | 1.000 (1.000) | 1.000 | 1.000 | 0.000 | 1.000 | 0 | 0 |
| recorded_only/no_lineage | 0.000 (0.006) | 0.000 (0.008) | 0.980 (0.980) | 0.000 | - | 0.993 | 1.000 | 0 | 342 |
| rule_text_as_lineage/complete | 1.000 (1.000) | 1.000 (0.923) | 1.000 (1.000) | 1.000 | 1.000 | 0.000 | 1.000 | 0 | 0 |
| rule_text_as_lineage/no_lineage | 1.000 (1.000) | 0.000 (0.008) | 0.990 (0.990) | 0.610 | 1.000 | 0.388 | 1.000 | 0 | 130 |

Oracle (complete, recorded_only) task failures: 10 (all flagged: True)
