# Revocation blast radius: findings

> Design: `docs/revocation_blast_radius_design.md` (commit `f22a88f`, before results).
> Data: `results/revocation_blast_radius/part1_*`, plots in `plots/revocation_blast_radius/`.
> Deterministic, 0 model calls. 80 Phase 6 Codex notes, 20 MEME episodes (controlled evolving-memory setting).
> AMU-inspired fact-level lineage-gating adaptation (ours). Not official MEME results. No novelty claim.

## Part 1 (frozen): provenance granularity on the existing notes

A fact mention is a pair (memory unit, entity) where the unit's text states the entity's pre-change value (strict
matcher). There are 121 invalid mentions (the change makes them stale) and 174 valid mentions.

**57 of 80 notes are mixed:** they contain at least one fact that becomes stale and at least one that stays valid.

### Main table (strict matcher; 95% episode-clustered CIs; counts in parentheses)

| Representation | Residual stale rate | Benign preservation | Collateral loss (valid hidden / all valid) | Valid facts lost per stale fact removed | Memory units | Provenance links | Parents per unit | Metadata (bytes) |
|---|---|---|---|---|---|---|---|---|
| No provenance | 1.000 (121/121) | 1.000 (174/174) | 0.000 (0) | n/a | 80 | 0 | 0 | 1,360 |
| Note-level, 1 session edge | 0.008 [0.00, 0.03] (1/121) | 0.345 [0.29, 0.40] (60/174) | **0.655 (114)** | **0.95** | 80 | **80** | 1.00 | 4,860 |
| Note-level, entity edges | 0.008 (1/121) | 0.345 (60/174) | 0.655 (114) | 0.95 | 80 | 343 | 4.29 | 7,298 |
| Claim-level, bullets | 0.008 [0.00, 0.03] (1/121) | **0.960 [0.93, 0.99] (167/174)** | **0.040 (7)** | **0.06** | 402 | 298 | 0.74 | 12,844 |
| Claim-level, sentences | 0.008 (1/121) | 0.960 (167/174) | 0.040 (7) | 0.06 | 514 | 287 | 0.56 | 14,897 |
| Entity/fact oracle | 0.000 (0/121) | 1.000 (174/174) | 0.000 (0) | 0.00 | 295 | 295 | 1.00 | 13,926 |

Lenient-matcher sensitivity (`part1_results.md`):
* Note-level collateral 0.670 (130/194).
* Claim-level (bullets) collateral 0.062 (12/194), residual stale 0.000.

Same conclusion.

### Single point of failure (one provenance link lost)

| Representation | Links guarding stale facts whose loss exposes stale facts | Stale facts exposed per lost guarding link (mean / max) |
|---|---|---|
| Note-level, 1 session edge | 100% | 2.1 / 7 |
| Note-level, entity edges | 31% | 0.32 / 2 |
| Claim-level, bullets | 43% | 0.43 / 1 |
| Entity/fact oracle | 100% | 1.0 / 1 |

### Reading

1. **Whole-note revocation removes most of the still-valid information in the notes.**
   * Note-level provenance removes stale facts almost completely: 120 of 121 hidden. The one exception is the known
     sw_004 note, which states a value its session did not convey.
   * But it also hides 114 of 174 valid fact mentions (65.5%).
   * That is about 0.95 valid facts lost for every stale fact removed. Of everything revoked, about half was still valid.
2. **Claim-level provenance removes almost all of that collateral loss at the same security level.**
   * Residual stale rate is unchanged (0.008).
   * Collateral loss falls from 0.655 to 0.040, so 7 valid mentions are lost instead of 114.
   * The remaining loss comes from single sentences that state both a stale and a valid fact (8 mixed claims, e.g.
     "Has pre-diabetes and follows a low-sugar diet to help manage it").
   * The one stale mention left visible (pl_005 `financial_goal`) is a value split across two bullets.
3. **The cost is metadata.**

   | Representation | Memory units | Provenance links | Metadata bytes |
   |---|---|---|---|
   | Note-level, session edge | 80 | 80 | 4,860 |
   | Claim-level, bullets | 402 | 298 | 12,844 |

   Claim-level is about 5× the units, 3.7× the links and 2.6× the bytes of the session-edge representation. It is
   close to the entity/fact oracle (295 links), because each claim mostly states one fact.
4. **The coarse edge is a single point of failure.**
   * Under session-level provenance, every link that guards stale content exposes stale facts if it is lost:
     2.1 on average and up to 7 from one edge.
   * Finer representations spread the same protection over more links, so one lost link exposes at most 1–2 stale
     facts.
   * This matches Phase 7, where one lost note→session edge produced stale answers on three models.

### Decision rules (pre-registered)

* Blast radius is real: note-level collateral is 0.655, which is ≥ 0.20. **Yes.**
* Claim-level helps: the collateral drop is 0.615, which is ≥ 0.10, and claim-level RSR is 0.008, which is ≤ 0.10.
  **Yes.**

So the gate for Part 2 (consolidation G1–G5) is met.

### Caveats specific to Part 1

* **Claim-level provenance here is ideal.** Each claim is linked to exactly the facts whose values it states,
  recovered by the same matcher that defines the facts. A real system would have to record these links at write time
  (e.g. with an extractor), and its errors would raise residual stale rate or collateral loss.
* **Facts are pre-change values found by string matching.**
  * Paraphrased facts and rule statements ("if X changes, Y becomes Z") are not counted.
  * 166 of 402 bullet claims state no detected fact (narrative, rules, preferences). They stay visible in every
    representation.
* **Collateral is measured on state, not behaviour.** Whether hiding a valid fact changes an answer is the optional
  Part 3.
* **The setting is small:** 20 episodes and one note writer (Codex).

## Part 2: consolidation granularity

Pending: not started, as requested. Gate met.
