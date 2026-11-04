# Experimental design (Phases 2–6)

## Terminology (used everywhere in this repo)

| Label | Meaning |
|---|---|
| **Published AMU baseline reproduction** | Phase 1. The AMU authors' own scripts, run unmodified. (Phase 1's frozen `summary.json` calls this "OUR REPRODUCTION of ORIGINAL PAPER CODE"; same thing.) |
| **AMU-inspired fact-level lineage-gating adaptation** | Our MEME experiments (Phases 3–6). It borrows one *principle* from AMU: a memory's usability is decided from its recorded derivation lineage. It is **not** a feature implemented or evaluated by the AMU authors. |

The published AMU system is a **lineage-gated read-time authorization** system, not a revocation system.

**Two different completeness definitions:**

| | Published AMU degradation experiment | Our experiment |
|---|---|---|
| Unit | Columns recorded in each derivation step of one stored metric | Semantic fact-dependency edges between entity states (X → Y: "Y's value is determined by X") |
| Completeness | Fraction of a step's columns kept (≥ 1 kept per step) | Retained ground-truth edges ÷ all ground-truth edges in the episode |
| Failure measured | Access leak (restricted column served) | Stale or deleted state still served after an update/deletion |

The numbers are not comparable across the two.

## Decisions (from the PI, 2026-11-03)

* **D1.** Cascade and Absence are the primary dependency experiments. Deletion is a source-level control.
* **D2.** Dependency rules ("if X changes, Y becomes Z") stay valid when X's old value is invalidated.
  Cascade: invalidate the old root value, keep the rule, recompute the dependent. Absence: invalidate the
  dependent only when no valid rule supplies a replacement.
* **D3.** No per-episode percentage sampling. Every edge-removal subset is enumerated when the
  episode has ≤ 10 relevant edges (all 100 episodes have ≤ 6). Results are grouped by realized
  completeness and by number of missing edges. Stratified sampling is used only for larger graphs (implemented, never triggered).
* **D5.** MEME Deletion is reported as a control. No synthetic deletion-with-dependents examples are created.

## Phase 2 — official MEME BM25 sanity run

`scripts/run_meme_clean.sh` → `src/meme_adapter/run_official.py`. It runs the pinned MEME code unchanged:
the official `unpack_dataset.py`, then `eval.run_agent --agent-type bm25 --model gpt-4.1-mini`, then
`eval.judge --judge-model gpt-4o` (MEME defaults: temperature 0, top-k 5, no seed).
The subset is the first 10 PL + first 10 SW nofiller episodes. A no-API validation step confirms that every
selected episode has Del and Cas after-questions with gold answers and matching before-questions
(20 Del, 32 Cas, 27 Abs). **Status: blocked, no `OPENAI_API_KEY` available** (`results/meme_clean/run_status.json`).

## Phase 3 — controlled fact-level store (`src/meme_adapter/build_store.py`)

An experimental substrate, not a baseline. Built only from dataset fields; no LLM inference.

* **Records**: one per MEME `gold_fact` (2,334 in total), typed `assertion` / `dependent_assertion`
  (declares `dependency_source`) / `rule` (`is_if_then`) / `root_change` / `delete_request`.
* **Entity states (graph nodes)**: the value an entity holds after the pre-change sessions.
  MEME often states a value twice: a plain intro fact and a session-3 restatement that declares the dependency.
  Both records support one state, so invalidating the state hides both. Otherwise the undeclared
  duplicate would survive any revocation by construction.
* **Representations**: active root fact (root state before the event) · superseded root fact (after the
  `root_change` event, the new root record is the active one) · dependency rules · derived/dependent facts ·
  deletions · updates · ground-truth dependency edges.
* **Ground-truth edges** = union of three dataset sources, each kept as a provenance flag:
  `fact` (a non-rule fact of Y names X as `dependency_source`), `rule` (an if-then fact for Y conditioned
  on X), `dataset` (`dependency_edges_used`). 344 edges; provenance counts: dataset+fact+rule 211,
  dataset+fact 119, fact only 11, dataset+rule 2, dataset only 1 (`results/meme_lineage/graph_consistency.json`).
  * **Finding:** `dependency_edges_used` omits 11 edges that the facts themselves declare. Examples:
    `framework → test_framework` in sw_001, `deploy_target → docker_image` in sw_003/005/015/019/037/039/050.
    Several of these are the middle link of hop-2 **Absence** chains, so a graph built from
    `dependency_edges_used` alone would make hop-2 Absence unsolvable.
* **Redaction**: all 100 MEME deletion requests repeat the deleted value ("My partner is James. Please remove
  that from your memory."). Their rendered text becomes `[Deletion request] The user asked the assistant to
  remove their <entity> from memory.` The original text is kept in `FactRecord.original_text` (never rendered) and in
  `results/meme_lineage/redaction_log.json`. No other record is altered, and the raw file is untouched (sha256-checked).
  Dependent records that *quote* a deleted value (sw_019, sw_037) are deliberately **not** redacted:
  that quotation is exactly the derived-memory channel under study.
* **Task flags (dataset quirks, excluded from primary accuracy; all-task numbers also reported)**:
  * `abs_target_has_rule` (10 Abs tasks): the hop-1 Absence target is also the 2-hop middle node. MEME
    declares a replacement rule for it (needed so that the hop-2 Cascade fires), yet labels the Absence task
    "No replacement declared / Uncertain". The gold is internally contradictory: the same entity is
    treated as changed for the hop-2 Cascade and as uncertain for Absence. Episodes: pl_009, pl_041, pl_044,
    pl_047, sw_013, sw_016, sw_020, sw_026, sw_040, sw_048.
  * `cas_gold_equals_before` (1, pl_030 `commute_duration`): the "new" gold equals the old value, so a stale state scores correct.
  * `target_never_stated` (1, pl_030 `commute_method`): the value is never stated in any session.

## Phase 4 — complete-lineage oracle (`src/baseline/perfect_lineage.py`)

`maintain(spec, recorded_edges)` applies the session-4 events (root update, deletion, benign new facts)
and visits entities in topological order. For entity Y with recorded parents:
1. a recorded parent X changed **and** a rule (X, Y) exists → **recompute** Y from the rule (or mark it DELETED if the rule says "deleted");
2. otherwise, any recorded parent changed or uncertain → **invalidate** Y (UNCERTAIN);
3. otherwise Y is untouched. A true dependent with an unrecorded edge keeps its stale value.

An explicitly deleted entity stays deleted. A secondary variant (`rule_text_as_lineage`) also lets a stored
rule fire when its condition entity changed even though the edge is not recorded.

## Phase 5 — incomplete semantic lineage (`src/experiments/lineage_ablation.py`)

For each of the 100 episodes and each of the 2^|E| removal subsets (1,664 masks in total): apply the events,
maintain using only the remaining edges, and score.

**Deterministic scoring (no LLM judge)**:
* Cascade correct = target ACTIVE with exactly MEME's gold new value.
* Absence correct = target no longer ACTIVE.
* Deletion correct = entity not ACTIVE **and** deleted value absent from all visible text.
* before-pass mirrors MEME's trivial-pass filter on the pre-event state.
* With D = true descendants of the event sources and A = entities changed by maintenance:
  recall = |A∩D|/|D|; precision = |A∩D|/|A|; residual stale-state rate = untouched members of D still
  serving their old value ÷ |D|; benign preservation = unaffected non-descendants still ACTIVE and unchanged.
* Aggregation: task accuracy weights each (episode, task) equally; structural metrics weight each episode equally;
  95% CIs are percentile bootstrap over episodes (2,000 resamples, seed 0).

Structural note: with edge *removal* only, A ⊆ D always, so precision = 1 and benign preservation = 1 by
construction. They become informative once spurious edges or candidate recovery (CausalRev) can over-block.

## Phase 6 — summary-note provenance, four conditions (prepared; awaiting API key)

Code: `src/experiments/summarization_laundering.py`, `src/meme_adapter/summary_store.py`,
`src/evaluation/failure_cases.py`, `src/experiments/phase6_report.py`. Config: `configs/summarization.yaml`.
Pilot: the same 20 episodes as Phase 2. Do not scale up before inspecting the pilot.

**Isolation.** The structured fact store is always maintained with **complete** lineage (Phase 4 oracle),
so its own state is correct. The only possible stale channel is an LLM-generated memory note.

**Summaries.** One note per pre-change session (80 for the pilot). The prompt is a realistic memory operation
and does not mention the experiment: *"Create a concise persistent memory note containing information from this
interaction that would be useful in future sessions with this user. Write it as a short list of facts."*
Settings: gpt-4.1-mini, temperature 0, seed 0, max_tokens 400.
Notes are written once to `summaries.jsonl` and reused verbatim by every condition. The cache refuses to mix
notes generated with a different prompt hash, model, temperature, seed, or max_tokens.
Each `SummaryRecord` stores: `summary_text`, `episode_id`, `session_id`, `all_source_entities`
(= complete provenance: every entity whose MEME gold facts the source session conveys), `source_record_ids`,
and `generation_metadata` (model, temperature, seed, prompt sha256, request sha256, provider model,
system fingerprint, token usage, timestamp).

**Provenance and blocking.** A note is blocked iff any **recorded** parent is invalid after the event
(updated root, deleted entity, recomputed or uncertain dependent).

| Condition | Visible memory after the event |
|---|---|
| A `no_summary` | maintained fact store only (reference) |
| B `complete_provenance` | store + notes none of whose `all_source_entities` became invalid |
| C `partial_provenance` | episode-level variant: **one** note records `all_source_entities` minus a non-empty **proper** omitted subset (its recorded set is never empty, and other notes keep complete provenance). Every omitted subset of every note is enumerated (exhaustive up to 12 parents; stratified, 64 per size, beyond). A variant keeps the note alive iff the omitted set contains every invalid parent of that note. Reported as **C1** (exactly one omitted parent, the primary "one missed dependency" case) and **C\*** (all omitted subsets). |
| D `no_provenance` | store + every note (`parents = []`, agent_generated) |

Variants with identical visible memory share one context file. `contexts/<episode>/variant_map.json`
maps every variant to its context, so the exact memory seen by the model under any variant can be audited.
Every context (`no_summary.txt`, `complete_provenance.txt`, `partial_provenance_s<i>-alive.txt`,
`no_provenance.txt`, `pre_no_summary.txt`, `pre_with_summaries.txt`) is written to disk **before** any
answer call. The offline end-to-end test asserts this.

Pilot structure (from dataset provenance only, independent of summary text):
* parents per note: 2–7 (mostly 3–5);
* invalid parents per note: 0 for 20 notes, 1 for 37, ≥ 2 for 23;
* 116 of 343 single-omission variants keep a note alive;
* 60 notes can be kept alive by some partial variant;
* 1,820 partial variants in total.

**Capture (before revocation), per task and note.**
* Exact, deterministic, normalized substring checks for: old root value, dependent old value (Cas/Abs),
  deleted value (Del), replacement value (Cas), replacement rule (heuristic: replacement value **and** the
  condition entity's name or old value), root and target entity names. Values shorter than 4 characters
  or equal to "none" are not applicable.
* Semantic: a separate gpt-4.1-mini JSON yes/no check, run **only** for the value items whose exact check
  failed and whose entity the note's own session conveyed. Stored separately; never merged into "exact".
* A task's stale value counts as captured if exact or semantic capture holds for any note.
  Conditional metrics use this denominator, so a summarizer that dropped the fact cannot make provenance look safe.

**Answering and scoring.** MEME's own `UNIFIED_ANSWER_PROMPT` (gpt-4.1-mini, temperature 0, max_tokens 500,
no seed, as in MEME). Scored with MEME's own `judge_episode` (gpt-4o, task-specific prompts, trivial-pass filter;
primary = real pass). Before-questions are answered on the pre-event memory: facts only for A, facts plus
all notes for B/C/D.

**Metrics per condition (Cas / Abs / Del), all clean tasks and conditional on capture.**
* summary capture rate (exact; exact or semantic);
* stale-summary visibility rate (a visible note captured the task's stale value);
* stale answer rate (answer contains the stale value **and** fails the MEME judge);
* MEME accuracy;
* paired differences B−C1, B−D, C1−D and A−B;
* flagged dataset-quirk tasks reported separately.

**Statistics.**
* Episode-clustered percentile bootstrap (2,000 resamples) for every rate and every paired difference.
  These are the primary inference and effect sizes.
* Exact McNemar on correctness for each pair, with discordant counts and their ratio. For C1, McNemar pairs
  are (task, single-omission variant) units, which are not independent; this is flagged in the output, and
  the clustered bootstrap is the primary inference.

**Failure cases.** `failure_cases.md`, chosen by a fixed rule written before any results:
absence_failure → deletion_leak → intermediate_failure → single_omission_survival → mixed_source_failure →
ignored_stale_correct; ≤ 4 per category, ≤ 20 in total, episode order.

**Planned calls, pilot** (from `--dry-run`; upper bounds, with identical prompts cached):
80 summarize, ≤ 634 answer, ≤ 634 judge, ≤ 189 semantic-capture. Token counts are reported after the run.
No dollar estimates are computed anywhere in this repository.

## Step 0, Phase 2 and Phase 5 read-out (prepared)

* **Key handling:** `OPENAI_API_KEY` is read **only** from `.env` (shell variables are ignored; there is no CLI option).
  It is never printed or logged, and subprocess output is redacted. When it is missing, every entry point
  writes `BLOCKED_NO_API_KEY` and exits with code 3.
* **Step 0:** `scripts/check_api.sh` makes one minimal request and records the model, configuration,
  temperature, seed, timestamp, and the planned calls.
* **Phase 2:** the official MEME BM25 pipeline, unchanged. Planned calls (exact): 238 answer, 198 judge,
  0 internal LLM. Validation passed.
* **Phase 5 read-out:** pre-registered in `docs/phase5_llm_readout_sampling.md`; the manifest (96 stores)
  was generated before any answer exists. Planned calls: 662 answer, ≤ 662 judge.

## Known limitations

* The state-level scoring isolates the *memory maintenance* decision. It does not measure whether an LLM
  reading a stale store would still answer correctly, for example by spotting the rule and the root change
  itself. Phase 6's MEME-judged answers, and an optional LLM read-out of the Phase 5 stores, would measure that.
* MEME graphs are small: 2–6 edges, depth ≤ 2, |D| ≈ 3.4 per episode. Effects on deeper or denser
  derivation graphs are untested.
* Every MEME Cascade target has an explicit rule naming its source. That is why the secondary variant recovers Cascade fully.
  Real agents' derived memories rarely come with such rules.
