# Provenance annotation noise: how much error can fine-grained revocation tolerate? (design, pre-registered)

> Committed before any noisy result. Frozen inputs: Part 1 `d73980b`, Part 2 `9145c84`, Part 3 `82ea456`, paper `cc89549`.
> Deterministic, 0 model calls. No change to claim segmentation (Part 2 fact-G1 = Part 1 bullet claims).

## 1. Question

Fine-grained (claim → fact) provenance looked strong in Parts 1–3, but its links were ideal. How much recording error can
it tolerate before it loses its advantage over coarse whole-note/session provenance? Two error types are studied
separately:
* **False negatives (FN):** missing true links. These mainly threaten security.
* **False positives (FP):** spurious links. These mainly threaten utility.

## 2. Base representations and p = 0 check

* **Coarse:** session-G4 (whole note → 1 source-session link), from the frozen Part 1/2 implementation:
  * RSR = 1/121 = 0.008;
  * collateral = 114/174 = 0.655.
* **Fine:** fact-G1 (Part 1 bullet claims, Part 2 content scheme). The true parents of a claim are the facts whose
  pre-change values it states.
* **p = 0 check (done before this commit):** RSR = 1/121 and collateral = 7/174 = 0.040. This reproduces Part 1.
* **Link counts:**
  * 298 true claim → fact links on 236 of 402 claims.
  * 127 of them point to invalidated facts.
  * 81 claims guard stale facts: 54 with 1 invalidated parent, 15 with 2, and 12 with ≥ 3.

## 3. Noise models (fixed)

**Unit of noise:** claim → fact provenance links. The claims themselves never change.

* **FN (primary).** Each of the 298 true links is removed independently with probability p.
  * A claim may lose all its links only if that happens naturally under the sampling.
  * *Disclosure:* the FN expectation is mathematically identical to Part 2's independent link-loss analysis for fact-G1,
    so the mean FN curve must reproduce Part 2 (expected exposure ≈ 5.7 of 121 at p = 10%).
  * New here: the distribution over trials, the parent-count breakdown, and comparisons against the coarse baseline.
* **FP (primary, per-claim model).** Each of the 402 claims independently receives **one** spurious link with
  probability p.
  * The target is drawn uniformly from the claim's **candidate pool**: facts from the same episode (entities with a
    usable pre-change value in the structured store) that are not true parents of that claim.
  * Pool size is 8–19 per claim (mean 14.5); about 36% of pool facts are invalidated by the change.
  * A spurious link to a valid fact has no effect. A spurious link to an invalidated fact revokes the claim.
* **FP (secondary, per-link model; for the structural analysis).** For each true link of a claim, one spurious link is
  added to the same claim with probability p, drawn without replacement from the pool. Claims stating more facts
  therefore receive more spurious links. This is used to test how collateral grows with spurious-parent count and unit
  size.
* **Combined grid.** FN ∈ {0, 5, 10, 20, 30}% × FP ∈ {0, 5, 10, 20, 30}%, primary models, applied independently. If time
  allows, the asymmetric settings 5% FN + 10% FP and 10% FN + 5% FP.
* **Levels.**
  * First run: 0, 5, 10, 20, 30%.
  * Full set: + 1, 40, 50%, added after the first curves without changing the scheme.
* **Trials and seeds.** 1,000 trials per level. The trial seed is `numpy.random.default_rng([E, round(1000·p_fn),
  round(1000·p_fp), t])` with E = 7 (experiment id) and t = 0..999.

## 4. Visibility rule (unchanged from Parts 1–2)

* A claim is revoked iff any of its **recorded** links points to an invalidated fact.
* A fact mention is visible iff some unrevoked claim of its note states it, or no claim states it (split value).

## 5. Metrics (per trial, then mean, median and 2.5–97.5% interval over trials)

* Residual stale rate (RSR).
* Collateral loss.
* Benign preservation.
* Security success = 1 − RSR.
* Valid lost per stale removed.
* Dominance indicator.

## 6. Crossover definitions (fixed before results)

* **Tolerance:** absolute stale-rate tolerance **0.02** over the coarse RSR, giving a threshold of 0.008 + 0.02 = 0.028.
* **Security crossover (FN):** the smallest FN rate at which the fine mean RSR exceeds 0.028. It is reported as the
  bracketing grid levels plus linear interpolation.
* **Utility crossover (FP):** the smallest FP rate at which the fine mean collateral reaches the coarse collateral
  (0.655). The rate at which the upper 97.5% bound reaches it is also reported.
* **Dominance (grid cell):** the fraction of trials with RSR ≤ 0.028 **and** collateral < 0.655. The cell's mean RSR and
  mean collateral are also shown as two raw heatmaps.
* **Secondary comparison (equal noise for coarse).** The coarse session link is corrupted at the same rate:
  * FN: a blocked note's session link is missing with probability p, so the note becomes visible.
  * FP: a note receives one extra link to another session of the same episode with probability p, and is blocked if that
    session conveyed an invalidated entity.
  * Fine and coarse are then compared at matched p.

## 7. Robustness and structure

* **Episode leave-one-out** on the mean curves: does the fine-vs-coarse ordering change at any level?
* **FN redundancy.** Group stale mentions by the number of recorded links that guard them (the sum over the claims that
  state the mention of their invalidated parents): 1, 2, 3+. Report empirical exposure per group at each FN level,
  against the analytic p^k.
* **FP structure.** Collateral by claim size (number of valid facts the claim states). In the per-link FP model, collateral
  by the number of spurious links a claim received.

## 8. Planned plots

1. FN rate vs RSR, with the coarse baseline and the tolerance line.
2. FP rate vs collateral, with the coarse baseline.
3. Two raw heatmaps (mean RSR, mean collateral) over the FN × FP grid, plus a dominance-share heatmap.
4. FN exposure by number of guarding links.

## 9. Stop rules

* If p = 0 does not reproduce Part 1, stop (it does).
* Do not change segmentation, pools or sampling after seeing curves, except to fix a bug.
* If intervals are noisy, add trials rather than changing the design.
* Behavioural follow-up (3 noise levels × 24 Part 3 cases, Qwen/Llama) is optional and only after the state-level
  results are frozen.
