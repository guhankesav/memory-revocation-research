# Learned claim→fact provenance extraction: design (pre-registered, committed before inference)

> Code: `src/experiments/learned_provenance_extraction.py` (committed together with this file, before any Qwen/Llama call).
> Outputs: `results/learned_provenance_extraction/`, `plots/learned_provenance_extraction/`, findings in
> `docs/learned_provenance_extraction_findings.md`.
> Exploratory local open models. Deterministic scoring. Not official MEME results. No frozen file is modified.

## 1. Question

Can an actual LLM infer claim→fact provenance accurately enough for fine-grained revocation to keep the benefits we
measured with the controlled reference mapping (residual stale 1/121 = 0.008, collateral 7/174 = 0.040), compared with
coarse whole-note session provenance (0.008 / 0.655)? The provenance-noise experiment predicts that about 96% link recall
is needed to stay within the pre-registered +0.02 stale tolerance of perfect coarse provenance. Here the links come from
real model inference, not synthetic noise.

## 2. Reference and terminology

* **Controlled reference provenance mapping** = the frozen `parents` field of
  `results/revocation_blast_radius/part1_claims.jsonl`: each bullet claim is linked to every entity whose pre-change value
  it states (strict value matcher). It is **not** absolute causal ground truth. We measure agreement with it.
* Counts confirmed before inference: **402 claim units, 298 reference links, 80 Codex notes, 20 episodes**.
* The reference mapping is never shown to a model. It is used only for evaluation.

## 3. Data and candidate pool

* Claims: the frozen Part 1 bullet segmentation (no re-segmentation), local IDs `c0, c1, …` = suffix of the frozen ID.
* Candidate pool for a note: **all MEME fact records of the note's own source session** (`session_index` equal to the
  note's; sessions 0–3 only). No future facts, no change-session information, no facts from other sessions or episodes.
  Pool size: mean 4.8 records per note (min 2, max 10). Rule records ("If my health condition changes, …") are part of the
  session and are included.
* Each candidate shows: record ID, entity, value, original source text (truncated at 300 characters).

**Pool ceiling (computed before inference, deterministic).** 266 of the 298 reference links point to an entity that has
a record in the note's source session. The other 32 (24 of them to invalidated entities) mostly refer to the episode root
fact introduced in session 0 and restated in a later note, e.g. "User has pre-diabetes" in pl_006:s3. So:
* the maximum achievable link recall with this pool is **266/298 = 0.893** (below the 96% requirement by construction);
* the reference mapping restricted to the pool gives residual stale **6/121 = 0.050** and collateral **5/174 = 0.029**.

This ceiling is reported as its own row. It is a property of the pre-specified pool, not of the models.

## 4. Mapping predictions to the evaluation

Predicted links are (claim, source record) pairs. Each record maps to its entity, and evaluation is at the
(claim, entity) level, the same level as the reference mapping. Several records of one entity collapse to one link.

## 5. Models and settings

* Qwen 2.5 7B (`qwen2.5:7b`, Q4_K_M) and Llama 3.2 3B (`llama3.2:3b`, Q4_K_M), the local Ollama models already used in the
  project. No new model, no Codex.
* Ollama `/api/generate`, `format: "json"`, options: temperature 0, seed 0, num_ctx 8192, num_predict 1024. (Phase 7 used
  the same settings with num_predict 256; the larger output budget is needed for one JSON object per note.)
* One call per note per model: 80 + 80 calls. Every call is cached on disk (`cache_<model>.jsonl`). Up to two retries on
  transport errors only.
* Run order: Qwen, then Llama, with the identical prompt. The prompt is fixed by this commit and will not be changed after
  seeing any result. The only permitted post-hoc change is a parsing fix.

## 6. Prompt (fixed)

The exact template is `PROMPT_HEAD` / `build_prompt` / `PROMPT_TAIL` in the code. A complete rendered example (pl_006:s3) is
saved at `results/learned_provenance_extraction/prompt_example_pl_006_s3.txt`. In summary:

> For each claim, identify every source fact needed to support or justify that claim. A claim may depend on zero, one,
> or several source facts. Label each relevant pair DIRECT or POSSIBLE; do not list pairs with no meaningful relationship.
> Missing a true supporting fact is costly, so include uncertain links as POSSIBLE. Do not link unrelated facts.
> Return only JSON: `{"c0": [{"source_record_id": "...", "relation": "DIRECT"}], "c1": []}`.

## 7. Relation definitions

* **DIRECT:** the source fact clearly supports, states, or is necessary for the claim.
* **POSSIBLE:** the source fact plausibly contributes to the claim or its dependency, but the relationship is uncertain.
* **NONE:** no meaningful provenance relationship (omitted from the output).

## 8. Operating points and ensemble (fixed now)

* **Strict:** DIRECT links only.
* **Recall-first:** DIRECT + POSSIBLE.
* **Union-recall (the only ensemble):** union of Qwen recall-first and Llama recall-first links. No other ensembles, no
  majority vote.

Reference rows (deterministic, no model): ideal fine (full reference mapping), pool-restricted reference ceiling, a
lexical pool baseline (link a claim to every pool record whose value string appears in the claim under the same strict
matcher), and coarse whole-note session provenance. Because the reference mapping is itself value matching, the lexical
baseline is close to the pool ceiling by construction. It is a sanity check, not a competitor.

## 9. Parsing rules

* `json.loads` of the model output. If the object is a single wrapper (e.g. `{"claims": {...}}`), unwrap it.
* Keys must be the note's claim IDs. Record IDs must be in the note's pool; anything else is dropped and counted.
* Relations are upper-cased; anything other than DIRECT/POSSIBLE is dropped and counted.
* Failed notes contribute no links (i.e. count as missed links) and are reported.

## 10. Metrics

**Extraction quality** (vs reference, (claim, entity) level): predicted links, TP, FN, FP, recall, precision, F1,
stale-link recall (recall on reference links to invalidated entities), and "recall ≥ 0.96?" YES/NO.

**Revocation outcome** (frozen Part 1 evaluation, algorithm unchanged: a claim unit is hidden iff its recorded parents
intersect the invalidated entities; strict matcher; 121 stale / 174 valid mentions): residual stale rate, collateral
loss, benign preservation (95% episode-clustered CIs as in Part 1), valid facts lost per stale fact removed, link count.
Compared with ideal fine (0.008 / 0.040) and coarse whole-note (0.008 / 0.655), and with the pre-registered tolerance
0.028.

**Interpretation rules.** Finding A (practical) only if an extractor reaches about 96% recall and low collateral. Finding B
(bottleneck) if individual models fail the recall requirement. Finding C (union helps) only if union-recall materially
lowers residual stale while collateral stays far below 0.655. No generalization beyond this dataset.

## 11. Error audit

About 20 errors, drawn with a fixed seed (random.Random(0)) from the union of Qwen and Llama recall-first errors
(about 2/3 false negatives, 1/3 false positives), read by hand. Missed-link categories: literal fact missed,
dependency/inference link missed, multi-fact claim, paraphrase, ambiguous segmentation, reference-mapping artifact,
outside candidate pool, other. False-positive categories: rule/future-value record linked, dependency-source fact
linked, related-but-unstated fact, reference-mapping artifact, other.

## 12. Stop conditions

One experiment only. No prompt tuning after results (parsing fixes only). No new models, no retraining, no vector
database, no change to the reference mapping or to any frozen file. If the run cannot finish cleanly, the presentation
is left as it is.
