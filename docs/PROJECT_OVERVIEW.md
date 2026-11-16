# Memory revocation under incomplete provenance: project overview

**Research question.** How can a long-term-memory agent safely revoke information when its LLM-generated memories have
incomplete provenance?

**Working hypothesis.** LLM-generated memories keep dependencies on source information that explicit provenance does
not record. When that source later changes or is revoked, those hidden dependencies let stale information stay active
and change later behaviour.

This page explains what we built, how the pieces fit together, and where each result lives. Detailed numbers are in the
per-phase findings docs listed at the end.

---

## 1. The system in one picture

```mermaid
flowchart LR
    subgraph Interaction["Conversation history (MEME episode)"]
        S0[Session 0] --- S1[Session 1] --- S2[Session 2] --- S3[Session 3]
        EV["Later session: change event<br/>root fact updated + one fact deleted"]
    end

    subgraph Store["Memory"]
        F["Structured fact store<br/>(complete fact-level lineage,<br/>Phase 4 maintenance)"]
        N["Generated memory notes<br/>(one LLM summary per session)"]
        P["Recorded provenance<br/>note → session → entities<br/>(may be incomplete)"]
    end

    S0 & S1 & S2 & S3 -->|facts| F
    S0 & S1 & S2 & S3 -->|"LLM summarizer<br/>(transformation boundary)"| N
    N -.->|"provenance edge<br/>(can be lost here)"| P

    EV -->|invalidate root + dependents| F
    F -->|"invalidated facts<br/>(entity, old value)"| G{"Lineage gate:<br/>block note if provenance<br/>reaches an invalidated fact"}
    P --> G
    N --> G
    G -->|visible notes| C["Answer context =<br/>active facts + visible notes"]
    C --> LLM["Answering LLM<br/>(Codex / Qwen / Llama)"]
    LLM --> A["Answer scored deterministically<br/>vs MEME gold"]

    IDR["ImplicitDependencyRecovery (Part 2)<br/>S1 value/entity mention<br/>S2 dependency language<br/>S3 session re-attribution<br/>S4 embedding similarity"]
    F --> IDR
    N --> IDR
    S0 & S1 & S2 & S3 -.->|raw transcripts| IDR
    IDR -->|"flag + block notes<br/>with hidden dependency"| G
```

Plain-text version of the same flow:

```
sessions ──facts──────────────► structured store (complete lineage) ──invalidated facts──┐
   │                                                                                       ▼
   └──LLM summarizer──► generated notes ──► recorded provenance (may lose edges) ──► LINEAGE GATE ──► visible notes
                              │                                                            ▲             │
                              └──────────► ImplicitDependencyRecovery (S1–S4) ──flags──────┘             ▼
                                                                            context ──► answering LLM ──► answer ──► scoring
```

### Why the generated note is the only stale channel

The structured fact store is always maintained with **complete** lineage: when a root fact changes, all its dependents
are invalidated or recomputed. Stale information can therefore reach the answering model only through a generated note
that survives the gate. That isolates the effect of note provenance.

### The three provenance representations (Phase 7)

```
A  entity level        note ──► entity₁, entity₂, …, entityₖ      (lose one note→entity edge)
B  session level       note ──► session                           (lose the single note→session edge)
C  two level           note ──► session ──► entity₁ … entityₖ     (case 1: lose note→session;
                                                                   case 2: lose one session→entity edge)
```

A note is blocked iff its recorded provenance reaches any invalidated entity.

---

## 2. Phase history

| Phase | What | Status | Key result |
|---|---|---|---|
| 1 | Published AMU baseline reproduction (authors' code) | done | Reproduced. AMU is read-time lineage-gated **authorization**, not revocation. |
| 3–5 | Our AMU-inspired fact-level lineage-gating adaptation on MEME nofiller (100 episodes, 2,334 records, 344 dependency edges, 1,664 masks) | done | Complete lineage gives 1.000 on every task. Recall degrades with lineage completeness: 1.000 / 0.707 / 0.481 / 0.225 / 0.119 / 0. The failure is **silent stale state**: precision stays at 1.0. |
| 6 | Real LLM-generated notes, Codex CLI, 20 episodes (`EXPLORATORY_CODEX_BACKEND`) | done | Notes keep the soon-to-be-stale values 85–97% of the time. Without provenance, Absence correctness falls 1.00 → 0.79. One missing *entity* parent rarely matters. |
| **7** | **Provenance granularity**: entity vs session vs two-level, 3 answering backends | **done, GO** | One missing note→session edge raises Absence stale answers by +0.15 (Codex), +0.28 (Qwen 2.5 7B) and +0.26 (Llama 3.2 3B), all with CIs excluding 0. One missing entity edge changes nothing. |
| **Part 2** | **ImplicitDependencyRecovery** (first interpretable baseline) | **done; stop condition hit** | Recall 0.95, false blocking 0.05, and Absence stale answers drop to 0 on all three backends, but it flags the **same notes as a plain lexical baseline**. |

## 3. What is reused, what is new

* **Reused unchanged:** MEME dataset (sha-checked), the 80 Phase 6 Codex summaries, the context renderer, MEME's answer
  prompt, deterministic scoring, and all 629 Phase 6 Codex answers. Phase 7 sent **0 new Codex calls** for its main
  experiment: all 160 rendered contexts are byte-identical to Phase 6's.
* **New in this round:**
  * an open-weight local backend (`src/utils/ollama_backend.py`) with a disk cache and deterministic settings
    (temperature 0, seed 0);
  * the granularity experiment (`src/experiments/phase7_granularity.py`), whose structural equivalences
    (complete A = B = C, C1 = B, C2 = A) are asserted in code;
  * the recovery method (`src/experiments/implicit_dependency_recovery.py`);
  * open-source embeddings (`nomic-embed-text`).

## 4. Backends and labels

| Label | Backend | Used for |
|---|---|---|
| `EXPLORATORY_CODEX_BACKEND` | Codex CLI 0.166.0, ChatGPT account. Model identity not exposed. | Phase 6 summaries; Codex answers |
| `EXPLORATORY_OSS_BACKEND` | Ollama 0.40.16: `qwen2.5:7b` (Q4_K_M), `llama3.2:3b` (Q4_K_M) | answers (open-weight families) |
| (none) | `nomic-embed-text` via Ollama | recovery signals S3/S4 |
| official | OpenAI API + MEME gpt-4o judge | **not run**: no `OPENAI_API_KEY` |

**None of these are official MEME results.** Scoring is deterministic string matching; undecidable answers are
counted and kept, never forced.

## 5. Machine

Apple M4 (10 cores), 24 GB unified memory, no CUDA, under 2 GB free disk after model downloads. The small disk is why
Llama 3.2 **3B** (not a 7B) is the second family, and why we use embeddings through Ollama rather than a torch install.

## 6. Where everything is

| What | Path |
|---|---|
| Phase 7 design (pre-registered) | `docs/phase7_provenance_granularity_design.md` |
| Phase 7 findings | `docs/phase7_provenance_granularity_findings.md` |
| Phase 7 data | `results/phase7_provenance_granularity/` (`results.md`, `results_<arm>.json`, `task_outcomes_<arm>.jsonl`, `conditions.jsonl`, `decision.json`, `plots/`) |
| Part 2 design (pre-registered) | `docs/implicit_dependency_recovery_design.md` |
| Part 2 findings | `docs/implicit_dependency_recovery_findings.md` |
| Part 2 data | `results/implicit_dependency_recovery/` (`note_signals.jsonl`, `behaviour_<arm>.jsonl`, `results.md`, `failure_cases.md`, `plots/`) |
| Literature check | `docs/literature_check_2026-11.md` |
| Earlier phases | `docs/baseline_findings.md`, `docs/phase6_codex_exploratory.md`, `docs/reproduction_log.md` |

## 7. How to reproduce this round

```bash
ollama serve &                       # Ollama 0.40.x; models: qwen2.5:7b, llama3.2:3b, nomic-embed-text
P=.venv/bin/python
$P -m src.experiments.phase7_granularity --arm codex      # Phase 7 from cached Phase 6 Codex answers
$P -m src.experiments.phase7_granularity --arm qwen       # ~600 local calls, ~18 min on an M4
$P -m src.experiments.phase7_granularity --arm llama
$P -m src.experiments.phase7_granularity --report         # tables, gate decision, plots
$P -m src.experiments.implicit_dependency_recovery --signals
$P -m src.experiments.implicit_dependency_recovery --behaviour qwen     # also: codex, llama --op-only
$P -m src.experiments.implicit_dependency_recovery --report
```

Every call is cached. Re-running reuses identical prompts and makes no new model calls.

---

## 8. Final decision questions (this round)

| # | Question | Answer |
|---|---|---|
| 1 | Does one missing transformation-boundary provenance edge create behavioural stale-memory failures? | **Yes, in this setup.** Losing one random note→session edge raises Absence stale answers by +0.15 (Codex), +0.28 (Qwen) and +0.26 (Llama), all CIs > 0. If it is the stale-carrying note's edge: 0.46 / 0.85 / 0.81. Not every missing edge matters (benign notes' edges do nothing). |
| 2 | Are Absence dependencies still the most vulnerable? | Yes, on all three backends. Cascade stays protected. Deletion is protected for Codex but **nearly as exposed as Absence for Qwen and Llama** (70% leak with no provenance). |
| 3 | Does the effect reproduce with another model family? | **Yes, blind,** with Qwen 2.5 7B and Llama 3.2 3B, and more strongly than with Codex. Family and size are confounded. |
| 4 | Can hidden dependencies be recovered from generated memory text? | Yes, on MEME: notes restate values nearly verbatim. |
| 5 | Recovery recall achievable? | 0.95 at the pre-registered τ (eval 0.93); 1.00 with session re-attribution alone (post hoc). |
| 6 | Precision cost? | Precision 0.98, false blocking 1/20 benign notes (and that note is stale-carrying). |
| 7 | Stale answers prevented? | Absence goes to **0** for every backend and scenario: Qwen 22/26 → 0, Codex 5/26 → 0 (no provenance); Codex 12 → 0 and Qwen 22 → 0 (one edge lost). Deletion leaks for Qwen 14/20 → 1. |
| 8 | Benign memory incorrectly blocked? | 1 of 20 benign notes. Separately, whole-note blocking hides 65% of still-valid values that sit inside dependent notes, the same cost as the oracle. |
| 9 | Which dependency types remain difficult? | Stale values that appear only as **paraphrases** (both Deletion misses), and dependencies the note does not state. |
| 10 | Is causal verification necessary? | **Not shown.** Precision is already high; the remaining errors are recall on paraphrase. |
| 11 | Scale to all 100 MEME episodes? | **Yes, for the deterministic part** (signals, classification, provenance conditions, including sw_019/sw_037), which is cheap. For behaviour, run a pre-registered subset with Qwen (about 30 calls per episode). First make recovery non-trivial (paraphrasing summaries), otherwise scaling only re-confirms that lexical matching suffices. |
| 12 | Does the literature still leave a gap? | **Narrow, yes** (abstract-level check). Recorded-lineage cascade revocation exists (AfterDeleteBench, MemoRepair, Execution-State Unlearning), and text-based provenance reconstruction has 2009–2015 precedent. Recovering **unrecorded** note dependencies to restore revocation is listed as open by AfterDeleteBench. Full texts must be read before any "first" claim. |
| 13 | Narrowest defensible contribution? | (a) An empirical finding: in a controlled MEME adaptation, losing a single transformation-boundary provenance edge (note→session) is sufficient to cause stale Absence and Deletion answers across three exploratory model backends, whereas single fine-grained semantic edge loss is not. (b) A measurement: on these notes, a simple post-hoc lexical recovery against the store's invalidated facts restores oracle-level revocation behaviour at about 5% false blocking. The multi-signal method is **not** shown to add value yet. |

## 9. What we are NOT claiming

* Not official MEME results; no MEME judge was run; Codex model identity unknown.
* Not "all LLM agents", not "one missing edge always breaks revocation".
* AMU does not implement any of this; it is read-time authorization.
* No novelty claim for the recovery method.

## 10. Suggested next steps

1. Run the prepared `qwen_full` arm, so an open model writes its own notes and capture is measured for an open model.
2. Make recovery hard: use paraphrasing or abstractive summary prompts, and multi-session consolidated notes
   (many-to-many). Pre-register S3 re-attribution as the primary signal.
3. Run the 100-episode deterministic evaluation (including sw_019 and sw_037), then a pre-registered behavioural subset.
4. Read the AfterDeleteBench, MemoRepair and Execution-State Unlearning full texts; re-check novelty.
5. Run the official API backend if an `OPENAI_API_KEY` becomes available, labelled separately.
