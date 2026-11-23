# Write-time vs post-hoc provenance under semantic transformation: findings

> Design `498f73a` (committed before any generation). Code: `src/experiments/write_time_vs_posthoc_provenance.py`.
> Data: `results/write_time_vs_posthoc_provenance/`:
> * `results.md`, `results.json`;
> * `claims_and_provenance.json` (every generated claim with write-time, post-hoc and reference links);
> * `writer_cache_*.jsonl` and `posthoc_cache_*.jsonl` (raw model outputs);
> * `run_*.log`.
>
> Plots: `plots/write_time_vs_posthoc_provenance/`.
>
> Writers and extractors: Qwen 2.5 7B and Llama 3.2 3B (local Ollama, temperature 0, seed 0, JSON mode). Source scope S2
> (sessions 0..t). 20 MEME-derived episodes, 80 notes per writer × style. Value-anchored controlled reference, and the frozen
> evaluator is unchanged. Exploratory, in this controlled MEME-based setting and under these writer prompts; not official
> MEME results.

## 0. Run integrity (what went wrong, what was done)

| Issue | Effect | Action |
|---|---|---|
| Disk full (ENOSPC) during Qwen post-hoc on Qwen notes | 7 notes (T1) had no output | Re-ran exactly those 7 calls (same prompt, same options); no other change |
| Qwen writer: Ollama HTTP 500 mid-generation in JSON mode | 3 of 240 notes (sw_002:s3, sw_003:s3 in T1; sw_006:s3 in T2) | Deterministic on retry; counted as writer failures: empty notes, so their facts count as memory omission |
| Llama writer cited source IDs without the episode prefix (`s2:f1` instead of `pl_004:s2:f1`) | 1,136 citations (103 in T1, 823 in T2, 210 in T3) initially counted as invalid | **Parsing fix** after the Llama block: expand `sK:fN` to `<episode>:sK:fN` (unambiguous within a note). Expanded IDs pointing to future sessions or nonexistent records stay invalid. No post-hoc prompt depends on citations, so nothing was re-run |
| Llama writer output cut off at the 1,536-token limit (30+ claims, mostly generic advice) | 7 / 3 / 1 notes (T1 / T2 / T3) failed JSON parsing | Counted as writer failures (empty notes); not repaired |
| Post-hoc outputs cut off at 1,024 tokens | Qwen 1 note; Llama 2 + 5 + 1 notes | Counted as parse failures; not repaired |
| Llama post-hoc adds empty extra keys (`"c1": []`) | 0 links lost | None needed (diagnostic noise) |

Invalid writer citations that remain after the fix:
* Qwen: 2 / 2 / 8 (T1 / T2 / T3).
* Llama: 55 / 123 / 23. These are future-session IDs, nonexistent IDs, or claim IDs cited as sources, and they count as writer errors.

Notes that state a value outside S2 (unsupported): Qwen 3 / 3 / 4, Llama 1 / 1 / 1.

Prompts, the evaluator and the reference were not changed. There were no manual edits and no hand labels.

## 1. Main comparison (recall-first operating point; strict rows in `results.md`)

"Same-model post-hoc" means the writer's own model reconstructing provenance afterwards from the identical claims.

| Writer | Style | Retained | Write-time recall | Same-model post-hoc recall | Other-model post-hoc recall | Union recall | Lexical recall |
|---|---|---|---|---|---|---|---|
| Qwen | T1 literal | 261/304 = 0.859 | **0.796** | 0.784 | 0.723 (Llama) | 0.854 | 0.991 |
| Qwen | T2 paraphrased | 237/304 = 0.780 | **0.820** | 0.718 | 0.643 | 0.827 | 0.990 |
| Qwen | T3 consolidated | 229/304 = 0.753 | **0.895** | 0.796 | 0.818 | 0.935 | 0.985 |
| Llama | T1 literal | 201/304 = 0.661 | **0.752** | 0.603 | 0.661 (Qwen) | 0.774 | 0.997 |
| Llama | T2 paraphrased | 129/304 = 0.424 | **0.778** | 0.640 | 0.746 | 0.862 | 0.995 |
| Llama | T3 consolidated | 124/304 = 0.408 | **0.840** | 0.733 | 0.747 | 0.893 | 0.993 |

Precision:
* Write-time: Qwen 0.62 / 0.56 / 0.61; Llama 0.29 / 0.13 / 0.23. Llama over-cites heavily (it predicts 2.6–6.1× as many links as the reference).
* Post-hoc Qwen: 0.48–0.65.
* Union: 0.12–0.39.

## 2. Downstream revocation (frozen evaluator; threshold residual stale ≤ 0.028)

Each cell is stale visible / stale total = rate, then collateral (valid facts lost).

| Writer · style | Write-time | Same-model post-hoc | Union | Coarse whole-note | Reference |
|---|---|---|---|---|---|
| Qwen T1 | 5/107 = 0.047 · 0.022 FAIL | 6/107 = 0.056 · 0.022 FAIL | 3/107 = 0.028 · 0.156 FAIL* | 1/107 · 0.661 PASS | 0/107 · 0.028 |
| Qwen T2 | 5/107 = 0.047 · 0.063 FAIL | 10/107 = 0.093 · 0.038 FAIL | 4/107 = 0.037 · 0.310 FAIL | 1/107 · 0.665 PASS | 0/107 · 0.044 |
| Qwen T3 | 3/112 = 0.027 · 0.481 PASS | 9/112 = 0.080 · 0.455 FAIL | 2/112 = 0.018 · 0.673 PASS | 2/112 · 0.647 PASS | 1/112 · 0.462 |
| Llama T1 | 5/98 = 0.051 · 0.074 FAIL | 14/98 = 0.143 · 0.193 FAIL | 3/98 = 0.031 · 0.207 FAIL | **6/98 = 0.061 · 0.622 FAIL** | 0/98 · 0.037 |
| Llama T2 | 4/44 = 0.091 · 0.140 FAIL | 7/44 = 0.159 · 0.187 FAIL | 1/44 = 0.023 · 0.206 PASS | 0/44 · 0.654 PASS | 0/44 · 0.028 |
| Llama T3 | 1/52 = 0.019 · 0.207 PASS | 1/52 = 0.019 · 0.310 PASS | 0/52 · 0.322 PASS | 0/52 · 0.644 PASS | 0/52 · 0.034 |

\* 3/107 = 0.0280 is reported as FAIL by the frozen comparison (0.02804 > 0.028).

Stale universes differ by condition because the notes differ. Llama's T2/T3 notes contain far fewer stale mentions (44 and 52 vs 107 and 112), so its rates rest on small counts. The confidence intervals are in `results.md`.

## 3. Hypotheses

* **H1 (lexical degrades with transformation): not testable, as stated in advance.** Values were kept verbatim in every style, so lexical recall stays at 0.985–0.997.
* **H2 (post-hoc LLM extraction degrades gracefully but still loses dependencies): partly.**
  * Post-hoc recall did **not** fall monotonically with transformation. It is flat or rising from T1 to T3, with a dip at Qwen-written T2.
  * It loses dependencies in every condition (recall 0.60–0.82 for single extractors).
* **H3 (write-time preserves more dependencies): supported against single post-hoc extractors.**
  * Write-time recall is higher than same-model post-hoc in all 6 writer × style cells, by 1 to 15 points, and higher than the better single extractor in all 6.
  * Against the union, it is **not** supported: the union has higher recall in all 6 cells, but loses 1.5–7× more valid facts in T1/T2.
  * Write-time misses fewer stale facts than same-model post-hoc in 5 of 6 cells (tied at Llama T3).
* **H4 (higher recall leads to lower residual stale): partly.** It holds within most cells, but not across them. For example, Llama-T2 write-time (recall 0.778) leaks 0.091 while post-hoc Qwen (0.746) leaks 0.045. What matters is whether the *stale* links specifically are recovered, not overall recall.

## 4. What surprised us

1. **Transformation cost content more than provenance.**
   * Qwen keeps 86% → 75% of the session's facts from T1 to T3, while its write-time recall *rises* (0.80 → 0.90).
   * Llama keeps only 66% / 42% / 41%: it pads notes with generic advice (585–688 claims) and drops session facts.
   * The largest failure in this experiment is memory omission, not missed provenance.
2. **Consolidation removes the utility advantage of fine provenance.** In Qwen T3 even the perfect reference mapping loses 0.462 of valid facts, close to whole-note revocation (0.647), because one merged claim depends on many facts. Llama did not actually consolidate (288 claims), so its T3 reference collateral stays at 0.034.
3. **Coarse whole-note revocation leaked when the writer drew on history.**
   * Llama's T1 notes copy earlier-session values (including values that later become stale) into notes from unrelated sessions.
   * Session-level coarse provenance does not cover these, so it leaks 6/98 = 0.061 (FAIL), its first failure in this project.
   * Write-time and post-hoc claim-level provenance with an S2 scope do not have this blind spot.
4. **Over-citing is the write-time failure mode for the small model.** Llama write-time precision is 0.13–0.29, so its collateral is 2–3× Qwen's in T1/T2.

## 5. Conclusion (supported in this setting)

**Capturing provenance at write time recovers more reference dependencies than reconstructing them afterwards with the same model, and does so in every transformation style tested.**
* It does not reach the ~96% recall the noise model indicates is needed.
* It passes the 0.028 threshold only in the consolidated style, where fine provenance has already lost most of its utility advantage (Qwen) or there are few stale mentions (Llama).
* Redundant post-hoc extraction (the union) recovers more links than write-time, at a large collateral cost.
* With value-anchored transformation, rewording does not destroy provenance for either approach. The dominant losses are what the writer chooses to keep (memory omission) and, for consolidated notes, coarser claims.

Never claimed: "write-time provenance solves revocation", "post-hoc is impossible", "transformation always destroys provenance".

## 6. Limitations

* **Value-anchored styles:** paraphrase and consolidation change wording, not values, so H1 is untested, and value-dropping paraphrase is outside this experiment.
* **Models and data:** two small local writers and extractors, one prompt each, 20 episodes.
* **Reference:** value matching, so precision is a lower bound (see the S0 audit).
* **Small Llama stale counts:** 44 and 52 stale mentions in T2/T3.
* **Lost notes:** 14 of 480 writer notes were lost to deterministic server errors or output truncation; they count as omission.
* **Parsing fix:** the short-ID fix was made after seeing Llama outputs. It is a format normalization only and is documented above.
