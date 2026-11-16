# Phase 7: provenance granularity validation (design, pre-registered)

> Status: **design committed before any Phase 7 result was generated.**
> Scope: AMU-inspired fact-level lineage-gating adaptation (ours). Not AMU authors' work or claims.
> All model outputs are exploratory. None are official MEME results.

## 0. Question

Can **one** missing provenance relationship between a generated memory note and its source interaction let
stale information survive and change later answers?

Phase 6 measured provenance at entity granularity (note → every entity its source session conveys). There, one omitted
entity parent rarely freed a note, because MEME's session-3 notes usually have 2–4 invalidated parents. Phase 7 asks the
same question at the granularity where a real agent most plausibly loses provenance: the **transformation boundary**,
i.e. the single link between a generated note and the session it was generated from.

## 1. What is fixed (reused, not regenerated)

| Item | Source | Reuse |
|---|---|---|
| Dataset | MEME nofiller, sha256 `1687d028…1636`, same 20 episodes (pl_001–010, sw_001–010) | identical |
| 80 summaries | `results/phase6_codex_exploratory/summaries.jsonl` (Codex, `EXPLORATORY_CODEX_BACKEND`) | read-only, verbatim |
| Structured store | complete lineage, Phase 4 maintenance (`maintain`) | identical; generated notes are the only stale channel |
| Context rendering | `summarization_laundering.render_context` | identical function |
| Answer prompt | MEME `UNIFIED_ANSWER_PROMPT` | identical |
| Scoring | `src/evaluation/deterministic_answers.py` (strict and lenient) | identical; no LLM judge |
| Codex answers | `results/phase6_codex_exploratory/codex_cache.jsonl` | read-only lookup by the same cache key (same CLI version 0.166.0); new Codex calls only for contexts Phase 6 never rendered, cached in the Phase 7 directory |

Phase 6 files are never modified. All Phase 7 outputs go to `results/phase7_provenance_granularity/`.

## 2. Provenance representations

Notation: note `n_i` is generated from pre-change session `S_i`. `E(S_i)` = entities whose gold facts `S_i` conveys
(the Phase 6 definition of complete provenance). `Inv` = entities invalidated by the episode's change event
(root update + all its dependents + deleted entity), computed by the complete-lineage structured store.
A note is **blocked** iff its recorded provenance reaches an invalidated entity.

| Condition | Recorded graph | Single-loss perturbation | Visible notes after perturbation |
|---|---|---|---|
| **A entity** | `n_i → e` for all `e ∈ E(S_i)` | drop one `n_i → e` (every `(i, e)`) | Phase 6 C1 |
| **B session** | `n_i → S_i`; `S_i` is invalid iff `E(S_i) ∩ Inv ≠ ∅` | drop one `n_i → S_i` | complete-visible ∪ {n_i} |
| **C two-level, case 1** | `n_i → S_i → e` | drop `n_i → S_i` | same as B |
| **C two-level, case 2** | `n_i → S_i → e` | keep `n_i → S_i`, drop one `S_i → e` | note survives iff the remaining `E(S_i)` has no invalid entity |
| A none / D none | references | – | no notes / all notes |

Facts this design makes explicit, checked by assertions in code rather than assumed:
* **Complete A ≡ complete B ≡ complete C** in blocking decisions (all block a note iff `E(S_i) ∩ Inv ≠ ∅`).
* **C case 1 ≡ B** in visible memory.
* **C case 2 ≡ A single-loss** in visible memory, because each MEME session produces exactly one note in this setup.
  If this holds, it is a structural result: internal semantic edge loss inside a session behaves like entity-level loss.
* Removing the B edge is **not** the same as deleting all entity edges of a note in general (it is one edge, and it
  removes the note's only path to its source). It produces the same *visible memory* here only because each note has
  one source session.

The single-loss perturbations are enumerated **exhaustively** (every blocked note for B/C1; every `(session, entity)`
pair for A/C2). Perturbations that do not change visible memory are counted, not dropped.

## 3. Units, averaging and the threat model

* Unit of analysis: a clean task (Phase 6 flags excluded: `abs_target_has_rule`, `cas_gold_equals_before`,
  `target_never_stated`; flagged tasks reported separately).
* **B_miss (primary, uniform loss):** for each task, average the outcome over every blocked note whose edge could be
  dropped (each equally likely). This models "one random transformation-boundary edge is lost".
* **B_miss_targeted (secondary, per-task):** the dropped edge belongs to the note carrying the task's stale value
  (deterministic rule: latest-session note that captures it under lenient matching; if none, the latest blocked note).
  This models "the edge lost is the one that matters", and gives one paired observation per task for McNemar.
* **A_miss1 / C2_miss1:** average over every single removed entity edge (Phase 6 C1 definition).

## 4. Backends

Hardware (inspected 2026-11-16): Apple M4 (10 cores, integrated GPU, Metal), 24 GB unified RAM, **6.9 GB free disk**,
macOS 27.0.1. No CUDA. Runtimes present: Codex CLI 0.166.0, Ollama 0.40.16 (`qwen2.5:7b` already installed).
No LM Studio, vLLM, llama.cpp CLI, torch or transformers in the project venv.

| Arm | Summaries | Answerer | Label |
|---|---|---|---|
| CODEX | Phase 6 Codex (reused) | Codex CLI default model (identity not exposed) | `EXPLORATORY_CODEX_BACKEND` |
| QWEN | Phase 6 Codex (reused) | `qwen2.5:7b` Q4_K_M via Ollama | `EXPLORATORY_OSS_BACKEND` |
| LLAMA | Phase 6 Codex (reused) | `llama3.2:3b` Q4_K_M via Ollama | `EXPLORATORY_OSS_BACKEND` |
| QWEN_FULL (if time) | 80 **new** Qwen summaries, separate file | `qwen2.5:7b` | `EXPLORATORY_OSS_BACKEND` |

Why: the official OpenAI API backend is unavailable (no `OPENAI_API_KEY`). Codex is available and its Phase 6 answers
can be reused. Qwen 2.5 7B is installed and fits the machine. A second family is required; disk allows a ~2 GB model,
so Llama 3.2 3B (Meta) is the second family. Family and size are confounded (7B vs 3B); this is a stated limitation.
Gemma/Mistral 7B would need ~4–5 GB and leave too little disk headroom.

QWEN and LLAMA keep the Codex summaries fixed, so they isolate the **answering model**. QWEN_FULL (open model writes
its own notes) measures summary capture for an open model. It runs only after the three primary arms finish.

Ollama settings: `temperature 0`, `seed 0`, `num_ctx 8192`, `num_predict 256` (answers) / `512` (summaries),
`/api/generate` with the model's default chat template; model digest recorded. Cache key = sha256 of
(backend, model, digest, options, prompt). Only distinct prompts are sent.

## 5. Metrics (all clean tasks; Absence primary; Cascade and Deletion controls)

Per (task, condition): stale note visible (strict, lenient) · stale value in answer · **stale answer**
(stale value present and deterministic score wrong) · correct answer (decidable) · Absence hedge/refusal accuracy
(uncertainty marker and no stale value; equals deterministic Absence correctness) · undecidable answer count ·
provenance recall (share of stale-carrying notes still blocked) · **benign preservation** (share of notes with no
invalid parent that stay visible, plus share of *valid* entity values inside blocked notes that become invisible:
the over-blocking cost of coarse provenance).

Primary scoring mode = **lenient** for Absence (as in Phase 6); strict reported alongside.

Inference: episode-clustered bootstrap (2,000 resamples, seed 0) for every rate and every paired difference.
Exact McNemar only for one-pair-per-task comparisons (B_complete vs B_miss_targeted, B_complete vs D).
Uniform-average conditions are not independent pairs; their inference is the clustered bootstrap only.

## 6. Decision gate (pre-registered)

Primary contrast: **Absence stale-answer rate (lenient), B_miss (uniform) − B_complete**.

* **Codex criterion:** Δ ≥ 0.05 and 95% clustered CI lower bound > 0.
  *Disclosure:* Codex answers for these contexts were already produced in Phase 6 (the `sX-alive` contexts), and
  Phase 6 reported the "only the stale note survives" observation. The Codex test is therefore **not blind**.
* **Blind replication criterion:** the same criterion on at least one open-source backend (QWEN or LLAMA), whose
  answers do not exist before this design is committed.

| Outcome | Decision |
|---|---|
| Codex criterion and ≥ 1 open-source backend meet it | **GO** to Part 2 |
| Codex meets it; open-source point estimates > 0 but CIs include 0 | **GO (weak)**: proceed, flag the replication as unconfirmed |
| Codex fails, or open-source backends show Δ ≤ 0 | **NO GO**: stop and explain |

Secondary questions (reported, not gating): is Absence still the most vulnerable task? Does B_miss_targeted exceed
B_miss? Does C2 behave like A?

## 7. Model-call budget (calls, not dollars)

Answer jobs per backend ≈ (clean+flagged tasks × distinct post-change contexts) + 2 before-question contexts per task.
Phase 6 had 634 answer jobs over the same contexts. Phase 7 adds a context only for a blocked note that has no
Phase 6 `sX-alive` context (a note whose parents are all invalid). The dry run prints the exact count before calls.

| Arm | Expected new calls |
|---|---|
| CODEX | 0–40 (only contexts Phase 6 never rendered) |
| QWEN | ≈ 650 |
| LLAMA | ≈ 650 |
| QWEN_FULL | 80 summaries + ≈ 650 |

Scale sequence: 1 episode smoke test → 20 episodes. No 100-episode run in Phase 7.

## 8. Outputs

`results/phase7_provenance_granularity/`: `run_manifest.json` (git commit, dataset sha, model ids/digests, options,
prompt hashes, call counts, tokens when exposed, wall clock), `conditions.jsonl` (per-episode visible sets for every
perturbation), `task_outcomes_<arm>.jsonl`, `results.json`, `results.md`, `failure_cases.md`, `plots/`.
Findings: `docs/phase7_provenance_granularity_findings.md`.

## 9. Claims this phase can and cannot support

Can: whether, in this MEME adaptation and these exploratory backends, a single missing note→session edge produces
stale Absence answers. Cannot: anything about official MEME models, all agents, or "one missing edge always breaks
revocation".
