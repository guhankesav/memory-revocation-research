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

## Part 2 (frozen): consolidation granularity

> Design: `docs/revocation_blast_radius_design.md` §11, committed with the code at `c80a801` before the full run.
> Data: `results/revocation_blast_radius/part2_results.{md,json}`; plots `plots/revocation_blast_radius/part2_*.png`.
> Same 80 notes and the same 121 stale / 174 valid fact mentions as Part 1. No new text, 0 model calls.

**Setup.** Units are groups of adjacent bullet claims, kept in original order. The grouping never looks at which facts
become stale.

| Level | Unit |
|---|---|
| G1 | 1 claim |
| G2 | 2 claims |
| G3 | 4 claims |
| G4 | the whole note |
| G5 | all four notes of an episode |

Each level is run under two provenance schemes:
* **session:** unit → its source session(s). This is what most memory systems could record.
* **fact:** unit → the facts whose values it states. This is Part 1's claim-level provenance, aggregated.

Sanity checks: fact-G1 reproduces Part 1 claim-level exactly (7/174, RSR 0.008, 298 links), and session-G4 reproduces
Part 1 whole-note exactly (114/174, 80 links).

### Main table (strict matcher)

| Scheme | Level | Claims per unit | Units | Provenance links | Metadata bytes | Residual stale rate | Collateral loss | Benign preservation [95% CI] | Valid lost per stale removed | Stale exposed per lost link: mean / max |
|---|---|---|---|---|---|---|---|---|---|---|
| session | G1 | 1.0 | 402 | 402 | 26,400 | 0.017 | 0.598 | 0.402 [0.35, 0.46] | 0.87 | 0.40 / 5 |
| session | G2 | 1.8 | 221 | 221 | 14,511 | 0.017 | 0.598 | 0.402 [0.35, 0.46] | 0.87 | 0.70 / 7 |
| session | G3 | 3.2 | 127 | 127 | 8,341 | 0.008 | 0.609 | 0.391 [0.33, 0.45] | 0.88 | 1.20 / 7 |
| session | G4 | 5.0 | 80 | 80 | 5,100 | 0.008 | 0.655 | 0.345 [0.29, 0.40] | 0.95 | **2.00 / 7** |
| session | G5 | 20.1 | 20 | 80 | 3,960 | 0.000 | 1.000 | 0.000 | 1.44 | 0.00 / 0 |
| fact | G1 | 1.0 | 402 | 298 | 13,648 | 0.008 | **0.040** | 0.960 [0.93, 0.99] | 0.06 | 0.43 / 1 |
| fact | G2 | 1.8 | 221 | 291 | 9,678 | 0.008 | **0.201** | 0.799 [0.74, 0.85] | 0.29 | 0.33 / 1 |
| fact | G3 | 3.2 | 127 | 288 | 7,694 | 0.000 | **0.483** | 0.517 [0.43, 0.60] | 0.69 | 0.30 / 1 |
| fact | G4 | 5.0 | 80 | 295 | 6,633 | 0.000 | **0.626** | 0.374 [0.29, 0.46] | 0.90 | 0.30 / 1 |
| fact | G5 | 20.1 | 20 | 263 | 4,934 | 0.000 | **1.000** | 0.000 | 1.44 | 0.00 / 0 |

Medians and 95th percentiles of the per-link exposure, and the lenient-matcher table, are in `part2_results.md`. The
lenient matcher gives the same orderings: fact-scheme collateral 0.062 → 0.237 → 0.515 → 0.670 → 1.000.

**Episode dependence:** dropping any one episode moves collateral by at most about ±0.02 at every level (leave-one-out
ranges in `part2_results.md`), so no single episode drives the trend.

### Expected stale facts exposed under independent random link loss (exact)

| Scheme | G1 | G2 | G3 | G4 | G5 |
|---|---|---|---|---|---|
| session, p = 1% / 5% / 10% | 1.3 / 6.3 / 12.5 | 1.2 / 6.1 / 12.2 | 1.2 / 6.0 / 12.0 | 1.2 / 6.0 / 12.0 | 0.0 / 0.0 / 0.1 |
| fact, p = 1% / 5% / 10% | 0.5 / 2.8 / 5.7 | 0.4 / 2.1 / 4.2 | 0.4 / 1.8 / 3.7 | 0.4 / 1.8 / 3.7 | 0.0 / 0.0 / 0.05 |

(out of 121 stale fact mentions)

### Hypotheses

* **H1, links decrease with consolidation: only under session provenance.**
  * Session scheme: 402 → 80 links.
  * Fact scheme: 298 → 295 links across G1–G4. The link count is set by the number of facts, not units.
  * Byte size does fall with consolidation in both schemes (fact: 13.6k → 6.6k bytes) because there are fewer unit
    records.
* **H2, collateral increases with consolidation: supported under fact provenance, not under session provenance.**
  * Fact scheme: 0.040 → 0.201 → 0.483 → 0.626 → 1.000. Monotone, with a 0.59 spread over G1–G4.
  * Session scheme: flat at 0.60–0.66 over G1–G4, then 1.000 at G5. The small G1–G3 dip comes from 10 multi-line
    values that cross bullet boundaries and are counted as visible. It is not real localization.
  * **Smaller memory units only reduce collateral if the provenance is also finer.** Splitting a note while still
    linking each piece to the whole session changes almost nothing.
* **H3, single-link failure severity increases with consolidation: supported under session provenance.**
  * Mean stale facts exposed by one lost link: 0.40 → 0.70 → 1.20 → 2.00 (max 5 → 7) over G1–G4.
  * Under fact provenance it stays at most 1 at every level.
  * At G5 it drops to 0, because each episode unit is linked to several changed sessions, so losing one link never
    unblocks it.
* **H4, fine provenance localizes both collateral and failures: partly. The random-link-loss analysis gives a nuance
  that must be reported.**
  * Under session provenance, expected exposure is about p × 121 at every G1–G4 level. Each stale fact is guarded by
    exactly one session link whatever the unit size, so coarse units make failures **burstier** (larger worst case)
    but **not more frequent on average**.
  * Under fact provenance, **finer units expose more stale facts on average than coarser ones**: 5.7 at G1 vs 3.7 at
    G4 for p = 10%. A coarse unit holding several stale facts has several links that each block it, so one missing
    link does not unblock it.
  * **This reverses the "fine is safer" intuition on the expected-value axis within a scheme.**
  * Across schemes, per-claim fact provenance (fact-G1) still exposes less than half of what whole-note session
    provenance exposes (5.7 vs 12.0 at p = 10%), while keeping 96% of valid facts instead of 35%.
  * **What reduces exposure under random loss is redundant links to the changed sources, not small units.** G5 is the
    extreme: almost no exposure, and every valid fact lost.

### Answers to the Part 2 questions

1. **Is Part 1 a systematic function of granularity?**
   * Yes for collateral, under fact-level provenance: a monotone curve from 0.04 to 1.00 that holds up when any single
     episode is dropped.
   * No under session-level provenance, where unit size barely matters (0.60–0.66).
2. **How much metadata can consolidation save?**
   * Session scheme: from 402 to 80 links, and from 26.4k to 5.1k bytes.
   * Fact scheme: links barely change (298 → 295); bytes halve (13.6k → 6.6k).
3. **How much collateral does that saving introduce?**
   * Fact scheme: halving the bytes (G1 → G4) raises collateral from 0.04 to 0.63.
   * The cheapest representation that keeps most valid facts is fact-G1/G2. Every cheaper point loses ≥ 48% of valid
     facts.
4. **How much more damaging is one lost edge under coarse memory?**
   * Under session provenance, the mean exposure per lost link rises 5× from G1 to G4 (0.40 → 2.00). The worst case is
     7 stale facts from one edge, versus at most 1 under fact provenance.
5. **Do more fine-grained links make fine provenance more fragile under random loss?**
   * In expectation: not compared with coarse session provenance. Fact-G1 exposes 5.7 vs 12.0 for session-G4 at
     p = 10%.
   * Within the fact scheme: yes. Finer units lose the redundancy of multi-parent units (5.7 vs 3.7).
   * Coarse session provenance is about as fragile on average as fine session provenance, but burstier.
6. **Is there a Pareto frontier?**
   * Yes, in bytes vs collateral: fact-G1 (13.6k, 0.04) → fact-G2 (9.7k, 0.20) → fact-G3 (7.7k, 0.48) →
     fact-G4 (6.6k, 0.63) → session-G4 (5.1k, 0.66) → session-G5 (4.0k, 1.00).
   * Session-scheme G1–G3 are dominated: more bytes and no less collateral.
7. **Is there a reasonable middle granularity?**
   * Fact-G2 (2 claims per unit) keeps 80% of valid facts with about 30% fewer bytes than per-claim. Beyond that, utility
     drops quickly.
   * There is no middle point that keeps most utility with session-only provenance.
8. **Does this support making provenance granularity the central contribution?** Yes, as an empirical systems
   characterization in this controlled setting. The story is two findings together:
   * Revocation precision is governed by the granularity of the provenance **targets** (facts vs sessions), not just
     the memory units.
   * Coarse provenance trades a small metadata saving for large collateral loss and bursty single-link failures.

   Caveats: it rests on one note writer (Codex), 20 episodes, string-matched facts and idealized fact-level links. It
   is not yet shown on behaviour (Part 3) or on a second domain.

### Motivating application (not tested here)

A coding agent stores one memory: "Tests use Jest. Build uses pnpm. Authentication uses OAuth. API listens on port
8080." The repository then moves from Jest to Vitest.
* With one coarse provenance link, the agent must either keep the memory (and keep stale Jest) or drop it (and lose
  pnpm, OAuth and the port).
* With fact-level links, only the Jest claim is revoked.

Our numbers quantify that choice in a controlled evolving-memory setting. We make no claim about any specific product.

### Part 3 candidates (not run)

`results/revocation_blast_radius/part3_candidates.json` lists 33 notes where:
* whole-note session revocation correctly hides a stale fact that has a MEME question;
* it also hides a valid fact that per-claim fact provenance keeps.

Example: pl_001:s0 holds the deleted partner "James" together with the hobby "pottery" and the diet "dairy-free".

Valid co-located facts generally have no MEME question, so Part 3 would need short authored questions (e.g. "What is my
hobby?"). That is a disclosed addition to MEME.
