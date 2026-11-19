# Revocation blast radius, Part 1 (deterministic, 0 model calls)

80 Phase 6 Codex notes, 20 MEME episodes. Fact mention = (memory unit, entity) whose pre-change value the text states. 95% episode-clustered bootstrap CIs. Counts in parentheses.

## Strict matcher (primary)

| Representation | Residual stale rate | Benign preservation | Global collateral | RBR (affected units) | Valid lost per stale removed | Units | Provenance links | Parents/unit | Metadata bytes | P(one link loss exposes stale) | Mean / max stale exposed per lost link |
|---|---|---|---|---|---|---|---|---|---|---|---|
| No provenance | 1.000 [1.00, 1.00] (121/121) | 1.000 [1.00, 1.00] (174/174) | 0.000 (0) | 0.000 | – | 80 | 0 | 0.000 | 1360 | – | – / – |
| Note-level (1 session edge) | 0.008 [0.00, 0.03] (1/121) | 0.345 [0.29, 0.40] (60/174) | 0.655 (114) | 0.982 | 0.950 | 80 | 80 | 1.000 | 4860 | 1.000 | 2.105 / 7 |
| Note-level (entity edges) | 0.008 [0.00, 0.03] (1/121) | 0.345 [0.29, 0.40] (60/174) | 0.655 (114) | 0.982 | 0.950 | 80 | 343 | 4.287 | 7298 | 0.312 | 0.321 / 2 |
| Claim-level (bullets) | 0.008 [0.00, 0.03] (1/121) | 0.960 [0.93, 0.99] (167/174) | 0.040 (7) | 1.000 | 0.058 | 402 | 298 | 0.741 | 12844 | 0.425 | 0.425 / 1 |
| Claim-level (sentences) | 0.008 [0.00, 0.03] (1/121) | 0.960 [0.93, 0.99] (167/174) | 0.040 (7) | 1.000 | 0.058 | 514 | 287 | 0.558 | 14897 | 0.635 | 0.635 / 1 |
| Entity/fact oracle | 0.000 [0.00, 0.00] (0/121) | 1.000 [1.00, 1.00] (174/174) | 0.000 (0) | – | 0.000 | 295 | 295 | 1.000 | 13926 | 1.000 | 1.000 / 1 |

## Lenient matcher (sensitivity)

| Representation | Residual stale rate | Benign preservation | Global collateral | RBR (affected units) | Valid lost per stale removed | Units | Provenance links | Parents/unit | Metadata bytes | P(one link loss exposes stale) | Mean / max stale exposed per lost link |
|---|---|---|---|---|---|---|---|---|---|---|---|
| No provenance | 1.000 [1.00, 1.00] (128/128) | 1.000 [1.00, 1.00] (194/194) | 0.000 (0) | 0.000 | – | 80 | 0 | 0.000 | 1360 | – | – / – |
| Note-level (1 session edge) | 0.008 [0.00, 0.03] (1/128) | 0.330 [0.28, 0.38] (64/194) | 0.670 (130) | 0.977 | 1.024 | 80 | 80 | 1.000 | 4860 | 1.000 | 2.153 / 7 |
| Note-level (entity edges) | 0.008 [0.00, 0.03] (1/128) | 0.330 [0.28, 0.38] (64/194) | 0.670 (130) | 0.977 | 1.024 | 80 | 343 | 4.287 | 7298 | 0.324 | 0.351 / 2 |
| Claim-level (bullets) | 0.000 [0.00, 0.00] (0/128) | 0.938 [0.89, 0.98] (182/194) | 0.062 (12) | 1.000 | 0.094 | 402 | 333 | 0.828 | 13461 | 0.397 | 0.397 / 1 |
| Claim-level (sentences) | 0.000 [0.00, 0.00] (0/128) | 0.943 [0.89, 0.98] (183/194) | 0.057 (11) | 1.000 | 0.086 | 514 | 323 | 0.628 | 15530 | 0.592 | 0.592 / 1 |
| Entity/fact oracle | 0.000 [0.00, 0.00] (0/128) | 1.000 [1.00, 1.00] (194/194) | 0.000 (0) | – | 0.000 | 322 | 322 | 1.000 | 15286 | 1.000 | 1.000 / 1 |

Other counts (strict): No provenance: affected_units=58; Note-level (1 session edge): affected_units=58, revoked_without_invalid_mention=3, val_hidden_outside_affected=7; Note-level (entity edges): affected_units=58, revoked_without_invalid_mention=3, val_hidden_outside_affected=7; Claim-level (bullets): unmapped_claims=166, affected_units=81, split_loss=12; Claim-level (sentences): split_loss=22, unmapped_claims=270, affected_units=98; Entity/fact oracle: affected_units=121
