# Experimental design (DRAFT, Phases 2–5 not started)

Status: Phases 0–1 are done. This document records what MEME actually contains, how we
propose to map it onto lineage-based revocation, and **where the original plan
conflicts with the published code/data**. Decisions marked **DECISION NEEDED** must be
settled before Phase 3 starts.

Labels used: ORIGINAL PAPER CODE · OUR REPRODUCTION · **OUR MEME ADAPTATION** · **OUR NEW EXPERIMENT**.

---

## 1. MEME as released (official repo @ `a4f10db`, HF dataset @ `e14c4e6`)

### Code architecture

```
code/agents/base.py      BaseMemorySystem: ingest_session(), retrieve(question)->str,
                         answer_question() = retrieve + UNIFIED_ANSWER_PROMPT to the answer LLM (temp 0)
code/agents/bm25_memory.py   sessions -> token-bounded chunks -> bm25s top-k (k=5), no internal LLM
code/eval/run_agent.py   per episode: feed sessions[0..before_pos] -> before_questions
                                      -> feed rest -> after_questions -> agent_<dom>_<id>_<type>_<model>.json
code/eval/judge.py       LLM judge (default gpt-4o, temp 0) with task-specific prompts;
                         ER = substring match; trivial-pass filter for Cas/Abs/Del
code/eval/golden_memory.py   oracle: inject gold facts as context (solvability ceiling)
code/dataset_tools/unpack_dataset.py  flat HF JSON -> <cond>_{pl,sw}/episode_NNN.json
```

The answer LLM and the judge both need `OPENAI_API_KEY` (or `ANTHROPIC_API_KEY` for a
Claude answer model; the judge always uses the OpenAI client). **No key is set in this
environment, so Phase 2 cannot run yet.**

### Data (`meme_nofiller.json`, 100 episodes, sha256 `1687d0…1636`)

Every episode has exactly 5 sessions: Fact Intro 1a, 1b, 1c, Fact Intro 2, Change+Delete Event.
`before_questions.position_after_session = 3`, `after_questions` after session 4.

Fields used for Deletion / Cascade (verified against the file):

| Field | Meaning |
|---|---|
| `root`, `root_change{before,after}` | entity whose value changes in session 4 |
| `dependency_edges_used[] {source,target,hop,pattern,is_2hop_middle?}` | **entity-level ground-truth DAG** for this episode (2, 4 or 5 edges; 358 total; 71 in the first 10 PL + 10 SW) |
| `entities[e] {before, after, task, cascade_source?, hop?, is_2hop_middle?}` | task codes: C=root, A=Cas target, B=Abs target, E=Del target, F/G/H=Agg/ER/Tr, `filler` |
| `sessions[i].gold_facts[] {fact_id, entity, value, fact_text, conveyed, has_dependency?, dependency_source?, is_if_then?, type?}` | **fact-level ground truth**. `type ∈ {root_change, delete}` in session 4; `is_if_then` marks pre-declared replacement rules |
| `tasks[] {type, target_entities, entity_values, gold_answer, cascade_source?, hop?}` | Del: 1 per episode (100); Cas: 164 (100 hop-1, 64 hop-2); Abs: 130 |
| `before_questions` / `after_questions` | the questions actually asked; Del/Cas/Abs `before` answers feed the trivial-pass filter |

Example `pl_001`: `health_condition` (root, lactose intolerance → high blood pressure)
→ `medication` (Quelmithin; rule: "if it changes, switch to multivitamin"; **Cas** hop-1)
→ `regular_appointment` (no rule; **Abs**)
→ `exercise_routine` (2-hop middle) → `fitness_facility` (Crysthene Pool → Velthari Studio; **Cas** hop-2).
Deletion: `partner = James`, removed in session 4 ("…Please remove that from your memory").

---

## 2. Mismatches between the original plan and the actual code/data

| # | Plan assumed | What the code/data actually does | Consequence |
|---|---|---|---|
| M1 | AMU provides lineage-based **revocation** | AMU is **read-time access control** by column permissions; nothing is ever revoked or deleted | The perfect-lineage revocation baseline is entirely **OUR MEME ADAPTATION** of the derivation-gating principle. There is no authors' code to reuse for it. |
| M2 | AMU "lineage completeness" = fraction of retained **edges** | AMU degrades the fraction of **columns per lineage record** (≥1 per step kept) | Our edge-retention curve is a *different operationalization*. Its numbers are not comparable to their Fig. 5, only the qualitative claim is. |
| M3 | Completeness levels 100/90/75/50/25/0 | AMU used 1.0/0.95/0.9/0.75/0.5 | Fine. We share 1.0/0.9/0.75/0.5. |
| M4 | Deletion cases have descendants to revoke | In **98/100** episodes the Del target has **no** dependency edges. Exceptions: `sw_019` (`ci_config`, a 2-hop middle with child `deploy_command`) and `sw_037` (`docker_image` → `dockerfile_path`) | Revocation recall over descendants is **undefined** (0 descendants) for 98 % of Deletion cases. Deletion accuracy cannot respond to edge removal except in 2 episodes. |
| M5 | Cascade = revoke a source, block descendants | Cascade is triggered by a root **value update**. Correct answers are a **new value** (Cas, given by an if-then rule fact) or "uncertain" (Abs) | "Revoke S" maps to *invalidating the root's old fact*. Blocking the old dependent facts is necessary for Cas but not sufficient: the if-then rule must stay usable. Abs (no replacement) is the cleanest "revoke → should be unavailable" case. |
| M6 | Derived memories are created by the agent | MEME's dependent facts are **stated by the user** with an explicit dependency ("this is determined by my lactose intolerance") | The ground-truth DAG is exact, but derivation is user-declared, not agent-computed. Phase 6 (LLM summarization) adds the agent-derived case. |
| M7 | Delete = drop the original fact | The deletion request fact itself contains the value ("My partner is James. Please remove that…") | A fact-level adapter must also tombstone the value inside the deletion request, otherwise the value survives revocation trivially. |
| M8 | BM25 baseline can be gated by lineage | BM25 indexes raw session chunks; one chunk mixes many facts | Lineage gating needs a **fact-level** memory. Proposal below: a gold-fact store (like MEME's own `golden_memory.py` oracle). BM25 stays the clean Phase-2 sanity check. |
| M9 | 5 seeds per level is enough | 71 edges in the 20-episode pilot, 358 in all 100 | Structural metrics (recall, precision, residual, benign) need **no LLM**, so we propose running them on all 100 episodes × ≥5 seeds for free. LLM-judged accuracy uses the 20-episode pilot. |
| M10 | Deletion/Cascade accuracy is judged deterministically | Official MEME scoring is an **LLM judge** (gpt-4o) + trivial-pass filter | We keep the official judge for accuracy (as required). Structural metrics are deterministic from the gold DAG, with no LLM judge invented. |

---

## 3. Proposed minimal adapter (OUR MEME ADAPTATION)

### 3.1 Ground-truth lineage graph (Phase 3, `src/meme_adapter/build_lineage.py`)

One node per `gold_fact` (`node_id = f"{episode}:{session_idx}:{fact_id}"`).
Edges come **only** from dataset fields, with no LLM inference:

* For a fact `f` with `dependency_source = X` and **not** `is_if_then`: add an edge
  `parent → f`, where `parent` is the **pre-change fact** for entity `X` (the earliest
  fact with `entity == X` that is neither `root_change` nor `is_if_then`).
* `is_if_then` rule facts: kept as nodes with metadata `role = "replacement_rule"` and
  a `rule_for = X` link. **DECISION NEEDED (D2)**: we propose they are *not*
  descendants of the old root value (they are triggered by the change, not derived from
  the old value), so revocation must not block them.
* `type = root_change` facts are the *new* root value. They are not descendants.
* `type = delete` facts are tombstone events: they revoke the matching entity's facts
  and their own `fact_text` is redacted in the gated store (M7).
* Consistency check: the entity-level projection of fact edges must equal
  `dependency_edges_used` for every episode. Any disagreement is reported, not patched.

Revocation targets per episode:
* **Cascade/Abs**: S = pre-change root fact. True descendants = all transitive children
  (hop-1 targets, the 2-hop middle and its children).
* **Deletion**: S = the deleted entity's fact (and its tombstone text). True descendants
  are usually ∅ (M4).

### 3.2 Gated fact memory (Phases 4–5)

`LineageGatedFactMemory(BaseMemorySystem)` lives in `src/` and subclasses MEME's
interface read-only:
* ingests gold facts (not raw chunks) with their recorded parents;
* `revoke(S)` marks S revoked and every **recorded** descendant blocked;
* `retrieve()` returns all non-blocked facts (episodes are about 20 facts, so no ranking is needed);
* answers via MEME's own `UNIFIED_ANSWER_PROMPT` and LLM, judged by MEME's own `judge.py`.

Comparison conditions: (i) no revocation (gold facts, nothing blocked), (ii) perfect
lineage, (iii) lineage with edges removed at each completeness level. The structural
metrics come from the graph alone.

### 3.3 Metric definitions (deterministic, from the gold DAG)

Let D = true descendants of S, B = nodes blocked by recorded-lineage revocation
(excluding S), and N = nodes that are not descendants of S and not S.
* Revocation recall = |B ∩ D| / |D| (undefined when D = ∅; reported as N/A and counted separately)
* Revocation precision = |B ∩ D| / |B| (undefined when B = ∅)
* Residual dependency rate = |D \ B| / |D| = 1 − recall
* Benign preservation = |N \ B| / |N|
* Lineage completeness = retained GT edges / total GT edges, sampled **without
  replacement per episode** with `k = round(c · |E|)`. **DECISION NEEDED (D3)**:
  per-episode vs. global pool sampling. Per-episode keeps every episode at ≈c, but with
  2–5 edges `round()` makes levels coarse (e.g. 2 edges at c = 0.9 → keep 2).

Note: with edge deletion only, precision is always 1 and benign preservation always 100 %
(removing edges can only shrink B). They become informative in Phase 6 and CausalRev,
where spurious blocking is possible. They are still reported so the table is complete.

---

## 4. Decisions needed before Phase 3

* **D1 (scope)**: Include **Absence** alongside Cascade? It is MEME's "dependent fact
  with no replacement" case, i.e. the purest test of "revoked → must be unavailable".
  Recommended: yes.
* **D2 (if-then rules)**: Treat `is_if_then` replacement rules as non-descendants of the
  old root value (recommended), or as descendants?
* **D3 (edge sampling)**: per-episode `round(c·|E|)` (recommended) or a global pool?
* **D4 (API)**: Phase 2 needs `OPENAI_API_KEY` for the official BM25 run (gpt-4.1-mini
  answers + gpt-4o judge). Approximate pilot cost for 20 episodes (about 11 questions each,
  short contexts) is a few US dollars. Alternative: a Claude answer model via MEME's
  adapter, but the judge still requires OpenAI.
* **D5 (deletion)**: Because of M4, Deletion accuracy will be flat across completeness
  levels except in `sw_019`/`sw_037`. Report it anyway as a sanity control (recommended),
  or construct deletion-with-descendants cases (that would be our own data, labelled as such)?
