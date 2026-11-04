# Phase 5 — edge-type importance, variant `recorded_only`

AMU-inspired fact-level lineage-gating adaptation (OUR MEME ADAPTATION / OUR NEW EXPERIMENT). Not a system implemented or evaluated by the AMU authors.
Lineage completeness = retained ground-truth semantic fact-dependency edges / all such edges in the episode (realized per edge mask). This differs from the published AMU experiment, which degrades the fraction of columns recorded per derivation step.
MEME nofiller, 100 episodes; every edge-removal subset enumerated (no random seeds). Accuracy is deterministic state-level scoring vs. MEME gold on clean tasks (excluded flags: abs_target_has_rule, cas_gold_equals_before, target_never_stated). [brackets] = 95% bootstrap CI over episodes.
Single-removal columns: only this one edge is missing; 'tasks broken' counts clean tasks that are correct with complete lineage and wrong without this edge.
marginal Δ = within-episode mean accuracy over ALL masks with the edge present minus with it missing, pooled over ALL clean tasks of that type in the episode (so it is diluted by tasks that are not downstream of the edge); averaged over edges of the type.

| Edge type | # edges | episodes | P(single removal breaks ≥1 task) | mean tasks broken (single removal) | mean stale dependents (single) | marginal Δ Cas | marginal Δ Abs | marginal Δ Del | examples |
|---|---|---|---|---|---|---|---|---|---|
| hop1 -> Abs (no rule) | 84 | 84 | 1.000 | 1.000 | 1.000 | 0.000 | 0.887 | 0.000 | ['Abs:approval_authority', 'Abs:backup_schedule', 'Abs:code_reviewer', 'Abs:commute_duration', 'Abs:commute_method', 'Abs:connection_string'] |
| hop1 -> Cas (rule) | 81 | 81 | 1.000 | 1.000 | 1.000 | 0.728 | 0.000 | 0.000 | ['Cas:approval_authority', 'Cas:backup_schedule', 'Cas:code_reviewer', 'Cas:commute_duration', 'Cas:commute_method', 'Cas:connection_string'] |
| hop1 -> intermediate (no rule) | 17 | 17 | 0.941 | 1.294 | 1.882 | 0.000 | 0.456 | 0.000 | ['Abs:build_command', 'Abs:build_tool', 'Abs:deploy_command', 'Abs:docker_image', 'Abs:dockerfile_path', 'Abs:test_command'] |
| hop1 -> intermediate (rule) | 68 | 64 | 0.971 | 1.368 | 2.059 | 0.368 | 0.052 | 0.000 | ['Abs:build_command', 'Abs:commute_duration', 'Abs:commute_method', 'Abs:deploy_command', 'Abs:dockerfile_path', 'Abs:favorite_restaurant'] |
| hop2 -> Abs (no rule) | 30 | 30 | 0.967 | 1.000 | 0.967 | 0.000 | 0.283 | 0.033 | ['Abs:build_command', 'Abs:commute_duration', 'Abs:commute_method', 'Abs:deploy_command', 'Abs:dockerfile_path', 'Abs:favorite_restaurant'] |
| hop2 -> Cas (rule) | 64 | 64 | 0.984 | 1.000 | 0.969 | 0.250 | 0.000 | 0.016 | ['Cas:build_command', 'Cas:commute_duration', 'Cas:commute_method', 'Cas:deploy_command', 'Cas:dockerfile_path', 'Cas:favorite_restaurant'] |
