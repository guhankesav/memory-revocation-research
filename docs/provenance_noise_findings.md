# Provenance annotation noise: findings (frozen)

> Design: `docs/provenance_noise_design.md` (commit `f599e29`, before results). First curves: `b424441`.
> Data: `results/provenance_noise/curves.{md,json}` (FN and FP curves, 8 levels) and `grid.{md,json}` (FN × FP grid).
> Plots: `plots/provenance_noise/` (curves, two raw heatmaps, dominance map).
> Deterministic, 0 model calls, 1,000 trials per level and per grid cell, with fixed seeds. The noise model was not
> changed after results. No behavioural follow-up was run (Part 3 already validates behaviour).

**Setup recap.**
* **Fine:** claim → fact provenance (Part 1/2 fact-G1). 298 true links, 127 of them to invalidated facts.
* **Coarse:** whole note → source session (session-G4).
* **FN:** each true link is removed independently with probability p.
* **FP:** each claim receives one spurious link with probability p, drawn uniformly from same-episode facts that are not
  its parents. Pool mean 14.5; about 36% of pool facts are invalidated.
* **p = 0** reproduces frozen Part 1: RSR 1/121, collateral 7/174.
* **Disclosed correction:** the redundancy analysis originally grouped stale mentions by links summed across every claim
  that states them. The corrected grouping (§4) counts links within one claim. No sampling, pool or metric changed.

## 1. Complete curves and equal-noise comparison

**Table 1.** Mean over 1,000 trials; the 95% trial interval is in parentheses.

| Error rate | Fine, FN: residual stale | Coarse, same FN: residual stale | Fine, FP: collateral | Coarse, same FP: collateral |
|---|---|---|---|---|
| 0% | 0.008 | 0.008 | 0.040 | 0.655 |
| 1% | 0.013 (0.008–0.025) | 0.018 (0.008–0.066) | 0.043 (0.040–0.057) | 0.658 |
| 5% | 0.031 (0.008–0.058) | 0.057 (0.008–0.140) | 0.057 (0.040–0.080) | 0.672 |
| 10% | 0.056 (0.025–0.099) | 0.105 (0.025–0.215) | 0.073 (0.052–0.103) | 0.689 |
| 20% | 0.108 (0.058–0.165) | 0.208 (0.083–0.355) | 0.106 (0.075–0.144) | 0.724 |
| 30% | 0.170 (0.107–0.240) | 0.308 (0.165–0.471) | 0.140 (0.098–0.184) | 0.756 |
| 40% | 0.238 (0.157–0.322) | 0.403 (0.240–0.570) | 0.173 (0.121–0.224) | 0.788 |
| 50% | 0.320 (0.223–0.421) | 0.511 (0.347–0.686) | 0.207 (0.155–0.264) | 0.821 |

Other effects:
* FN noise slightly *lowers* fine collateral (0.040 → 0.023 at 50%), because missing links only un-revoke claims.
* Under equal FN, coarse collateral also falls (0.655 → 0.326), but only by un-revoking whole notes, which carry their
  stale facts with them.
* FP noise never raises the residual stale rate (0.008 throughout).
* Secondary per-link FP model: collateral 0.219 at 50%.
* Leave-one-episode-out moves every mean by ≤ 0.02 and never changes the fine-vs-coarse ordering.

## 2. Security tolerance point and utility crossover (pre-registered definitions)

**A. Security tolerance.**
* Fine provenance first exceeds the pre-registered threshold of 0.028 residual stale (perfect coarse 0.008 + 0.02)
  between **1% and 5%** missing links: 0.013 at 1%, 0.031 at 5%.
* The curve is close to linear in this range, and linear interpolation puts the crossing at about 4.3%.
* In words: *staying within the pre-registered 0.02 absolute stale-rate tolerance of perfect coarse provenance requires
  approximately 96% provenance-link recall (at least 95%, given the tested bracket).*

This is a tolerance statement, not security equivalence. At p = 0, fine and perfect coarse have the same residual stale
rate.

**B. Utility crossover.** *No utility crossover was observed through 50% false-positive noise.* Fine collateral at 50% FP
is 0.207 (95% of trials ≤ 0.264), against 0.655 for perfect coarse.

## 3. FN × FP grid (pre-registered levels 0–30%; 40/50% were registered for the curves only)

* **Heatmap A** (`grid_heatmap_residual_stale.png`): mean residual stale rate.
  * The rows are set by FN: 0.008 / 0.031 / 0.056 / 0.108 / 0.170 at FN 0 / 5 / 10 / 20 / 30%.
  * Across a row, FP changes it only slightly downward (e.g. 0.170 → 0.156 at FN 30%), because a spurious link to an
    invalidated fact also revokes stale claims.
* **Heatmap B** (`grid_heatmap_collateral.png`): mean collateral.
  * The columns are set by FP: 0.040 → 0.140 across FP 0 → 30%.
  * Down a column, FN lowers it slightly.
  * Every cell is ≤ 0.140, far below 0.655.
* **Dominance map** (`grid_dominance_map.png`; secondary, threshold-based). This is the share of trials with RSR ≤ 0.028
  and collateral < 0.655:

  | FN rate | Share of trials where fine dominates perfect coarse (any FP level) |
  |---|---|
  | 0% | 1.00 |
  | 5% | 0.46–0.52 |
  | 10% | 0.07–0.11 |
  | ≥ 20% | ≈ 0 |

  The collateral condition holds in every trial of every cell. Dominance is decided entirely by the security condition,
  i.e. by FN noise.

## 4. Dependency redundancy versus representation redundancy

Two mechanisms work in opposite directions.

**A. Dependency redundancy (several invalidating links within one claim).** A claim with *k* links to invalidated facts
leaks only if all *k* are missed: about pᵏ under independent omission. Empirical exposure of stale facts stated by exactly
one claim:

| FN rate | 1 link (n = 51) | 2 links (n = 22) | 3+ links (n = 40) |
|---|---|---|---|
| 5% | 0.050 (p = 0.050) | 0.0027 (p² = 0.0025) | 0.0001 |
| 10% | 0.100 (0.100) | 0.011 (0.010) | 0.0004 |
| 30% | 0.302 (0.300) | 0.091 (0.090) | 0.015 |
| 50% | 0.499 (0.500) | 0.248 (0.250) | 0.091 |

The empirical values follow the analytic pᵏ closely, because the sampling is independent per link by construction. Almost
all stale exposure comes from the 51 single-link facts.

**B. Representation redundancy (the same stale fact repeated in several claims).** A repeated stale fact is exposed if
**any** copy survives. With *k* copies each guarded by one link, exposure is 1 − (1 − p)ᵏ; the general analytic form is
1 − Π(1 − p^{k_h}). For the 7 stale facts stated in two or more claims:

| FN rate | Exposure | Analytic |
|---|---|---|
| 5% | 0.026 | 0.024 |
| 10% | 0.051 | 0.053 |
| 30% | 0.218 | 0.216 |
| 50% | 0.457 | 0.449 |

That is roughly twice the single-copy rate at low p.

Implication: extra provenance links *within* a claim protect it, while duplicating stale content *across* claims or
artifacts multiplies the chances that one copy escapes revocation. The n = 7 multi-copy group is small, but it matches
the analytic prediction closely.

## 5. How to interpret false positives

FP noise is cheap here for a specific reason.
* Spurious links are drawn from plausible same-episode facts, and only about 36% of those facts are invalidated by the
  change.
* A spurious link to a fact that never changes has no revocation effect in this experiment.
* Under the per-claim model, a clean claim is revoked with probability ≈ 0.36 · p.

We therefore do **not** conclude that false positives do not matter. The supported statement is:

> *In our same-episode noise model, provenance false positives degrade utility much more slowly than false negatives
> degrade security.*

Settings where spurious links preferentially attach to volatile facts, or where many facts change at once, would make
false positives costlier.

## 6. Paper-ready findings

1. **Fine-grained provenance is far more sensitive to missing true dependencies than to plausible spurious ones.**
   * At 30% noise, FN raises stale exposure from 0.008 to 0.170.
   * At 30% noise, FP raises collateral from 0.040 to 0.140 and leaves stale exposure unchanged.
2. **Staying within the pre-registered security tolerance of ideal coarse provenance requires high provenance recall.**
   About 96% link recall is needed (the crossing lies between 1% and 5% missing links).
3. **Even heavy false-positive noise leaves fine provenance far below the collateral cost of whole-note revocation.** No
   utility crossover was observed through 50% FP (0.207 vs 0.655).
4. **Under equal link-omission rates, fine provenance stays better than coarse provenance on security throughout
   1–50%.** It shows 52–63% of coarse's stale exposure from 5% to 50% (74% at 1%, where both share the same 0.008
   baseline). The noise-induced increase alone is 48–62% of coarse's at every level, and collateral is lower at every
   level. Fine provenance degrades more gracefully than coarse provenance when both are imperfect. *(Corrected wording:
   an earlier version said 53–63% across 1–50%, which is wrong at 1%.)*
5. **Dependency redundancy protects, and representation redundancy exposes.**
   * Claims with several invalidating links leak about pᵏ.
   * Stale facts duplicated across claims leak about 1 − (1 − p)ᵏ, roughly twice as often as single copies at low noise.

## 7. Paper integration

**Placement:** a new results subsection after the granularity experiment (§8), titled **"Robustness to Imperfect
Provenance"**. It answers the limitation that the fact-level provenance experiments assume perfect annotation.

**Suggested text (about 250 words for the paper):**

> Our fact-level provenance so far assumed perfect claim → fact links. We relax this by corrupting the 298 true links in
> two ways: missing links (false negatives, each removed with probability p) and spurious links (false positives, one
> link per claim with probability p, drawn from same-episode non-parent facts), at 0–50% with 1,000 trials per level.
>
> The two error types fail differently. Missing links increase stale exposure roughly in proportion to p (0.056 at 10%,
> 0.170 at 30%). Spurious links increase collateral slowly (0.073 at 10%, 0.207 at 50%) and never increase stale
> exposure. Staying within a pre-registered 0.02 stale-rate tolerance of ideal coarse provenance requires about 96% link
> recall. In contrast, no utility crossover with whole-note revocation (0.655) occurs through 50% spurious links. When
> coarse provenance is equally imperfect, fine provenance leaks 52–63% as much stale information from 5% to 50% (74% at
> 1%), while keeping far more valid memory.
>
> Redundancy matters in two opposite ways. A claim with k independent links to changed facts leaks with probability
> about pᵏ. A stale fact repeated across k claims leaks if any copy survives, about 1 − (1 − p)ᵏ. A practical provenance
> extractor should therefore prioritize recall over precision, and memory systems should avoid duplicating content whose
> sources may be revoked.
>
> These conclusions hold for our same-episode noise model, in which only about 36% of candidate spurious targets are
> invalidated. They do not show that false positives are harmless in general.

**Limitations to add to §11:**
* The noise is synthetic and independent per link. Real extractors make correlated errors, e.g. systematically missing
  implicit dependencies.
* The FP pool is same-episode only.
* The FN expectation coincides with Part 2's random-loss model.
* Results are at the state level only; noisy provenance was not tested behaviourally.
