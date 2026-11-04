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

## Phase 6 — summarization provenance loss (`src/experiments/summarization_laundering.py`)

For each pre-change session, the configured LLM (`gpt-4.1-mini`, temperature 0, seed 0) writes a persistent memory note
from the raw conversation. The fact store itself is maintained with complete lineage, so the summary is the only gap.
* `summary_correct_provenance`: note.parents = entities conveyed in that session; the note is blocked if any parent changed.
* `summary_lost_provenance`: note.parents = [] (agent_generated); never blocked.
* `no_summary`: reference.

Metrics:
* Deterministic: visibility of the deleted value and of old Cas/Abs values (substring check, so a lower bound),
  and whether the summaries captured those values at all.
* Downstream: MEME's `UNIFIED_ANSWER_PROMPT` answered with gpt-4.1-mini on the visible store, scored by MEME's
  own `judge_episode` (gpt-4o, trivial-pass filter). Paired exact McNemar test, lost vs. correct provenance.

Pilot: 20 episodes, about 80 summaries + 474 answers + about 474 judge calls. **Status: blocked, no `OPENAI_API_KEY`.**

## Known limitations

* The state-level scoring isolates the *memory maintenance* decision. It does not measure whether an LLM
  reading a stale store would still answer correctly, for example by spotting the rule and the root change
  itself. Phase 6's MEME-judged answers, and an optional LLM read-out of the Phase 5 stores, would measure that.
* MEME graphs are small: 2–6 edges, depth ≤ 2, |D| ≈ 3.4 per episode. Effects on deeper or denser
  derivation graphs are untested.
* Every MEME Cascade target has an explicit rule naming its source. That is why the secondary variant recovers Cascade fully.
  Real agents' derived memories rarely come with such rules.
