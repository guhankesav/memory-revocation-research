# One-Page Summary

**What Should Memory Remember It Came From? Provenance Granularity and the Cost of Revocation in Persistent LLM Memory**

## Main contribution

- Revocation in persistent LLM memory depends on two separate design choices: how much information each memory unit consolidates, and what its provenance points to (the source session vs the specific facts).
- We characterize the resulting tradeoff among revocation precision, provenance recall, metadata cost, failure locality and redundancy, in a controlled MEME-based setting with 80 Codex-written notes and three answer models.

## Strongest result

- Whole-note (session) revocation hides 65.5% of still-valid co-located facts (114/174); claim-level fact provenance hides 4.0% (7/174), with the same stale suppression (1/121 visible in both): about 16× less collateral.
- When generated notes are the only memory, whole-note revocation answers the valid-fact question in 1 of 24 cases (utility 0.042) versus 0.917 (Qwen) and 0.792 (Llama) with claim-level provenance; security is 1.00 for both.
- One lost note→session link raises stale Absence answers by +15 (Codex), +28 (Qwen) and +26 (Llama) points.

## Robustness to imperfect provenance

- Staying within a pre-registered 0.02 stale-rate tolerance of perfect coarse provenance requires roughly 96% provenance-link recall (crossing between 1% and 5% missing links).
- Even at 50% plausible same-episode spurious links, collateral is 0.207 versus 0.655: no utility crossover observed.
- With equally imperfect links, fine provenance shows 52–63% of coarse provenance's stale exposure from 5% to 50% (74% at 1%).

## Strongest limitation

Fine-grained provenance links come from controlled value matching, not a real extractor, and the noise model is synthetic and independent. The 96% figure and the cheapness of spurious links are properties of this model. The generated-memory study uses 20 episodes and one note writer (Codex). Scoring is deterministic, so these are not official MEME results. Novelty claims wait for the full-text literature audit.

## Question for Professor Kingsley

Does this framing make sense as the central contribution: provenance granularity as a security–utility–robustness tradeoff, rather than simply “finer provenance is better”?

