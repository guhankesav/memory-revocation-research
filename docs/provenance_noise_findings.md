# Provenance annotation noise: findings (first curves)

> Design: `docs/provenance_noise_design.md` (commit `f599e29`, before results). Data: `results/provenance_noise/curves.{md,json}`.
> Plots: `plots/provenance_noise/fn_security_curve.png`, `fp_collateral_curve.png`.
> Deterministic, 0 model calls, 1,000 trials per level. Levels run so far: 0, 5, 10, 20, 30%. The pre-registered extra
> levels (1, 40, 50%) and the FN × FP grid have not been run yet.

**p = 0 check:** RSR 1/121 = 0.008 and collateral 7/174 = 0.040 reproduce frozen Part 1 exactly. This is asserted in code.

**Disclosed correction to one pre-registered analysis.** The design grouped stale mentions by the total number of
guarding links summed over every claim that states the mention. That conflates two things: a fact stated in two claims
is exposed if **either** claim stays visible, so extra copies weaken protection rather than add to it. The corrected
grouping counts links to invalidated facts **within one claim**. Both tables are reported in `curves.md`. No sampling,
pool or metric was changed.

## False negatives (true claim → fact links missing)

| FN rate | Fine: residual stale rate, mean (95% of trials) | Coarse with perfect links | Coarse with the same FN rate | Fine collateral |
|---|---|---|---|---|
| 0% | 0.008 | 0.008 | 0.008 | 0.040 |
| 5% | 0.031 (0.008–0.058) | 0.008 | 0.057 | 0.039 |
| 10% | 0.056 (0.025–0.099) | 0.008 | 0.105 | 0.037 |
| 20% | 0.108 (0.058–0.165) | 0.008 | 0.208 | 0.034 |
| 30% | 0.170 (0.107–0.240) | 0.008 | 0.308 | 0.030 |

* **Against perfect coarse provenance,** fine provenance exceeds the pre-registered stale tolerance (0.028) at about
  **4.3%** missing links (bracket 0–5%). At equal ideal accuracy the two representations have the same security, so any
  missing fine link costs security relative to a perfect coarse link.
* **Against coarse provenance with the same error rate,** fine provenance leaks **about half** as much stale information
  at every level (e.g. 0.056 vs 0.105 at 10%). This is consistent with Part 2's random-loss result: the FN expectation is
  the same model.
* FN errors leave collateral essentially unchanged (0.040 → 0.030). Missing links only un-revoke claims.
* Dropping any single episode changes the mean RSR by at most ±0.01 and never changes the ordering.

**Redundancy (corrected grouping):** exposure of a stale fact stated by one claim, by that claim's number of links to
invalidated facts.

| FN rate | 1 link (n = 51) | 2 links (n = 22) | 3+ links (n = 40) | Fact stated in 2+ claims (n = 7) |
|---|---|---|---|---|
| 10% | 0.100 (analytic p = 0.100) | 0.011 (p² = 0.010) | 0.0004 | 0.051 (≈ 2p) |
| 30% | 0.302 | 0.091 (0.090) | 0.015 | 0.218 |

* Multiple invalidated parents inside one claim give strong, near-multiplicative protection.
* Nearly all exposure comes from the 51 stale facts guarded by a single link.
* Copies of a fact in several claims are *anti*-redundant: any surviving copy leaks it.

## False positives (spurious same-episode links)

| FP rate | Fine collateral, mean (95% of trials) | Coarse with perfect links | Coarse with the same FP rate | Fine residual stale rate |
|---|---|---|---|---|
| 0% | 0.040 | 0.655 | 0.655 | 0.008 |
| 5% | 0.057 (0.040–0.080) | 0.655 | 0.672 | 0.008 |
| 10% | 0.073 (0.052–0.103) | 0.655 | 0.689 | 0.008 |
| 20% | 0.106 (0.075–0.144) | 0.655 | 0.724 | 0.008 |
| 30% | 0.140 (0.098–0.184) | 0.655 | 0.756 | 0.008 |

* **The utility crossover is not reached up to 30% FP.** At 30% spurious links, fine collateral (0.14) is still less than
  a quarter of coarse collateral (0.655).
* The reason is structural. A spurious link hurts only if it points to an invalidated fact, which is about 36% of the
  same-episode pool. Under the per-claim model a clean claim is revoked with probability ≈ 0.36 · p.
* FP errors never reduce security (RSR stays 0.008).
* **Secondary per-link model** (claims stating more facts get more spurious links): collateral 0.148 at 30%, almost the
  same. A clean claim with 2 spurious links is revoked about 0.71 of the time, versus about 0.38 with 1.
* Claim size has little effect here, because 147 of the 155 clean claims state a single valid fact.

## Reading so far (subject to the grid and extra levels)

* **The two error types fail differently.**
  * Missing links are a security problem: stale exposure grows roughly linearly with the FN rate, driven by
    single-link claims.
  * Spurious links are a utility problem: collateral grows slowly, and security is unaffected.
* **Utility is robust, security is not.**
  * The utility advantage over whole-note revocation survives heavy over-linking (≥ 30% FP).
  * Matching a *perfect* coarse baseline on security requires fine provenance recall of roughly ≥ 95–96%.
  * Against a coarse baseline with equally imperfect links, fine provenance is better on both axes at every level tested.
* **Practical implication.** A provenance extractor should favour recall over precision: over-linking is cheap,
  under-linking leaks stale facts. Linking each claim to several of its dependencies adds strong redundancy.

Pending, as pre-registered:
* levels 1, 40 and 50%;
* the FN × FP grid with dominance shares and two raw heatmaps;
* the optional behavioural follow-up.
