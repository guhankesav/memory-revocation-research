# What Should Memory Remember It Came From? Provenance Granularity and the Cost of Revocation in Persistent LLM Memory

*Draft, independent study report (Carnegie Mellon University), November 2026. Advisor: Prof. Sara Kingsley.*
*All model results are exploratory (Codex CLI, Qwen 2.5 7B, Llama 3.2 3B) with deterministic scoring. None are official
MEME benchmark results. Novelty claims are withheld pending a full-text literature review (Appendix D).*

---

## Abstract

Persistent LLM agents often store derived memories that summarize several source facts at once. When a source changes
or is revoked, the agent must remove its stale contribution without discarding everything else in the memory. We study
how the representation of provenance shapes this problem, using a controlled evolving-memory setting built on the MEME
benchmark. The setting has a fact-level lineage store, 80 LLM-written memory notes, and three answering models.

**Incomplete provenance.**
* With incomplete dependency lineage, stale state survives silently. At 78.6% lineage completeness, revocation recall is
  0.707 while precision stays at 1.0.
* Losing a single note-to-session provenance link raises stale Absence answers by 15–28 percentage points across three
  backends. Losing one fine-grained entity link has no effect.

**Collateral loss.** Conservative whole-note revocation removes stale facts (1/121 left visible) but hides 65.5% of
still-valid co-located facts. Fact-level provenance reduces this collateral to 4.0% at the same residual stale rate, at
roughly 3.7× the provenance links.

**Two granularities.** Varying memory consolidation and provenance targets separately shows that the two are distinct
design dimensions:
* Smaller memory units barely reduce collateral when provenance points at sessions (0.60–0.66).
* With fact-level targets, collateral rises monotonically with consolidation (0.04 → 1.00).
* Coarse session links create larger fault domains: up to 7 stale facts are exposed by one lost link.
* Under independent random link loss, finer units are not uniformly safer: redundant links can protect multiply-linked
  coarse units.

**Behaviour.** Whole-note and claim-level revocation suppress stale answers equally (1.000). When generated notes are the
only memory, whole-note revocation reduces utility on still-valid facts to 0.04, versus 0.79–0.92 with claim-level
provenance. When a redundant structured copy exists, the gap almost disappears, so redundancy can mask revocation-induced
utility loss.

We conclude that revocable memory design is a tradeoff among precision, metadata cost, failure locality, redundancy and
utility, not a single "finer is better" rule.

---

## 1. Introduction

Consider a coding agent that keeps a persistent memory of a repository:

> *Tests use Jest. Build uses pnpm. Authentication uses OAuth. The API server listens on port 8080.*

The repository then migrates from Jest to Vitest. The memory is now partly stale. If the agent keeps it, it may keep
recommending Jest. If it revokes the whole memory, it also forgets three facts that are still true. Enterprise assistants
face the same situation when a document is edited or a user's permission is withdrawn: summaries, preferences and
procedures derived from that source may hold a mix of now-invalid and still-valid content. We use these as motivating
scenarios only and make no claim about any deployed product.

Removing the stale contribution correctly requires **provenance**: a record of what each derived memory came from. Prior
work on lineage-gated access control, cascade repair and post-deletion unlearning shows that, *if* lineage is recorded,
derived state can be gated, repaired or removed (§2). Two practical questions get less attention:
* What happens when provenance is incomplete?
* How should provenance be represented, given that one memory often packs several facts together?

This paper characterizes these questions empirically. We separate two design choices that are often treated as one:
* **memory-unit granularity:** how much information is consolidated into one memory artifact;
* **provenance-target granularity:** what the artifact's provenance links point to, such as a source session or the
  individual facts the artifact states.

**Research questions.**
* **RQ1.** When dependency lineage or transformation-boundary provenance is incomplete, does stale information survive
  and change model answers?
* **RQ2.** When one generated memory mixes stale and still-valid facts, how much valid information does conservative
  whole-memory revocation remove, and how much does fact-level provenance recover?
* **RQ3.** How do memory-unit granularity and provenance-target granularity jointly affect collateral loss, metadata cost,
  single-link failure severity and robustness to random link loss?
* **RQ4.** Does state-level collateral loss become downstream utility loss without weakening stale-information
  suppression?

**Findings in brief.** In this controlled evolving-memory setting:
1. Incomplete lineage produces silent under-revocation, and one lost transformation-boundary link can bring back stale
   answers on three models.
2. Whole-note revocation hides about two thirds of valid co-located facts, which fact-level provenance reduces about
   sixteenfold.
3. Smaller memory units help only if provenance targets are also finer.
4. Fine provenance shrinks fault domains, but redundancy can make coarse multiply-linked units more robust to random
   link loss.
5. Collateral becomes large behavioural utility loss when the memory is the only copy of a fact, and redundancy hides it
   otherwise.

**Contributions.**
1. A controlled memory-lifecycle harness on MEME. It separates a structured fact store, LLM-written memory notes, and
   several provenance representations, with deterministic and pre-registered evaluation (§5).
2. Evidence that incomplete provenance causes silent stale state, and that a transformation-boundary link is a critical
   single point of failure (§6).
3. A quantification of *revocation blast radius*, the collateral loss of valid co-located memory under conservative
   revocation, and of its metadata cost (§7).
4. A two-dimensional granularity analysis covering collateral, metadata, fault-domain size, and a redundancy effect under
   random link loss that runs against the "finer is safer" intuition (§8).
5. A behavioural validation showing equal stale suppression, a large utility gap when notes are the only memory, and
   masking of that gap by redundant memory (§9).

---

## 2. Background and Related Work

*Most of the 2026 works below were reviewed at abstract level. Full-text verification is pending (Appendix D).*

**Long-term memory in LLM agents.** Agents increasingly persist information across sessions as raw transcripts, retrieved
chunks, extracted facts, or LLM-written summaries and memory files. Consolidating several interactions into a compact
memory is efficient, but it entangles many source facts within one artifact.

**Persistent memory as a security surface.**
* AgentPoison (Chen et al., NeurIPS 2024) and MINJA (Dong et al., 2025) show that adversaries can implant persistent
  memory records that later steer agent behaviour.
* MemPoison and MemSecBench (2026) study the persistence of poisoned memory and the difficulty of selective repair.

Our setting is benign (sources change or are revoked), but it shares the core problem: removing one contribution from
persistent derived state.

**Evolving-memory benchmarks.** MEME (Jung et al., 2026) evaluates memory systems on evolving multi-entity facts:
* *Cascade*: a dependent fact must be recomputed after its source changes.
* *Absence*: a dependent fact becomes unknown.
* *Deletion*: a fact must be forgotten.

MEME reports that current systems struggle with Cascade and Absence. We use MEME's data and dependency metadata as a
controlled substrate.

**Lineage-based control.**
* Lineage-Aware Memory Governance (AMU; Sangaraju & Vissa, IEEE Access 2026) gates the use of derived data by recorded
  derivation lineage. It is an authorization system, and its guarantees depend on lineage being complete. We reproduced
  its published repository results; our MEME experiments borrow only its gating principle.
* MemLineage (2026) records derivation graphs at write time for poisoning defence.

**Deletion and repair of derived state.**
* AfterDeleteBench (Saleh et al., 2026) retires derived memories by closure over recorded provenance. It describes this as
  an idealized upper bound, and it lists incomplete provenance and compressed summaries as open problems.
* MemoRepair (2026) withdraws and rebuilds descendants under an assumption of complete influence provenance.
* Execution-State Unlearning (Yao et al., 2026) repairs summaries and plans via a logged provenance graph.
* Agentic Unlearning (2026) uses dependency closure.
* "Can Agents Forget When Asked?" (2026) benchmarks forgetting and names over-deletion as a failure mode.

These works establish that derived state must be repaired. They generally assume the needed provenance exists. Our work
asks what different *representations* of that provenance cost in precision, utility, metadata and robustness.

**Provenance loss in consolidation.**
* Memory Provenance Laundering (2026) shows that LLM consolidation preserves content while dropping source and trust
  signals.
* MemLeak (2026) shows that deleted facts can be recovered from retained correlated content.

Classic provenance reconstruction rebuilt document lineage from text similarity (e.g. Deolalikar et al., TaPP 2009), so
recovering provenance from content is not new in itself. Fine- versus coarse-grained lineage is also a long-standing
topic in database and workflow provenance. Relating our findings to that literature is future work.

---

## 3. Problem Definition

* **Source fact.** A pair *(entity, value)* stated by the user in an interaction, e.g. *(medication, Dyntheral)*. Facts
  may depend on other facts: medication depends on health condition.
* **Memory artifact (unit).** A persistent text object visible to the agent at answer time, e.g. an LLM-written note
  summarizing one session.
* **Claim.** An atomic statement within an artifact. Here, a bullet or line of a note.
* **Provenance relation.** A recorded link from a memory unit to what it was derived from. The *target* may be:
  * a source **session** (transformation-boundary provenance);
  * the **entities** a session conveyed;
  * the specific **facts** the unit states.
* **Revocation event.** A source fact is updated or deleted. Dependents are recomputed if a replacement rule exists, or
  invalidated otherwise.
* **Stale information.** A fact mention whose entity has been invalidated by the event.
* **Valid co-located information.** A fact mention whose entity remains valid but which shares a memory unit with stale
  information.
* **Revocation rule (conservative).** A unit is blocked iff any of its provenance targets is invalidated. Blocking hides
  the whole unit.
* **Memory-unit granularity (u).** The amount of information per unit: claim, group of claims, note, multi-note.
* **Provenance-target granularity (t).** What the links point to: session vs fact.

**Metrics** (on fact mentions, i.e. pairs of memory unit and entity whose pre-change value the unit states):
* **Residual stale rate (RSR)** = stale mentions still visible / stale mentions.
* **Collateral loss** = valid mentions hidden / valid mentions.
* **Benign preservation** = 1 − collateral loss.
* **Valid lost per stale removed** = valid mentions hidden / stale mentions hidden.
* **Metadata cost** = units, provenance links, and serialized bytes of the unit → targets records.
* **Stale facts exposed per lost link** = the number of stale mentions that become visible when exactly one provenance
  link is removed.
* **Expected exposure under random loss** = with each link missing independently with probability *p*, computed exactly.

---

## 4. Overview of the Approach

We use a controlled *memory-lifecycle replay* rather than a production assistant:
1. Replay MEME conversations in order.
2. Let an LLM write persistent notes.
3. Maintain a structured fact store with complete lineage.
4. Apply MEME's change events.
5. Decide which notes remain visible under each provenance representation.
6. Ask the answering model MEME's questions with MEME's answer prompt.

Because the structured store always has complete lineage, a surviving note is the only channel through which stale
information can reach the model. Every comparison changes exactly one factor: which provenance links exist, or what they
point to.

---

## 5. Experimental Setup

![Figure 1](figures/fig1_architecture.png)

*Figure 1. The harness. MEME sessions are replayed. Codex writes one memory note per pre-change session, and each note
carries a provenance label. When a fact changes or is deleted, the lineage gate blocks notes whose provenance reaches an
invalidated fact. The answering model sees the structured facts plus the visible notes. The structured fact store, built
from MEME's answer key, always has complete lineage. Motivating example: a note mentioning both a medication (later
stale) and a hobby (still valid).*

**Data.** MEME *nofiller* split:
* 100 episodes: 50 personal-life, 50 software-project.
* Each episode has five sessions: four introduce facts, and the fifth updates a root fact and deletes another.
* Questions are asked before and after the change.

**Controlled fact store (Phases 3–5).**
* One record per MEME gold fact: 2,334 records.
* 344 ground-truth dependency edges, the union of fact-declared dependencies, if-then rules and MEME's
  `dependency_edges_used`.
* Maintenance follows recorded lineage: dependents with a replacement rule are recomputed, others become uncertain, and
  deletions are final.
* Deletion-request text, which repeats the deleted value, is redacted.
* We found 11 dependencies declared in fact text but missing from MEME's own list, 10 Absence items that contradict their
  own replacement rule, and 2 malformed items. Flagged items are excluded from primary metrics.

**Generated memory (Phases 6–7, Parts 1–3).**
* 20 episodes (pl_001–010, sw_001–010).
* Codex CLI (ChatGPT account; model identity not exposed) wrote one note per pre-change session (80 notes) from the
  flattened transcript, with a neutral prompt. Notes were written once and reused in every condition.
* Codex notes retain values that later become stale 97% (Cascade), 96% (Absence) and 85% (Deletion) of the time.

**Answering models.**
* Codex CLI (Phases 6–7).
* Qwen 2.5 7B and Llama 3.2 3B, Q4 quantization, via Ollama, temperature 0, seed 0. Family and size are confounded.
* All use MEME's `UNIFIED_ANSWER_PROMPT` with the visible memory as context and no retrieval step.

**Scoring and statistics.**
* Deterministic string rules with strict and lenient matching: Absence = hedged without the old value; Cascade = new
  value present and old absent; Deletion = deleted value absent. No LLM judge.
* 95% episode-clustered bootstrap CIs (2,000 resamples) and exact McNemar for paired comparisons.

**Harness and reproducibility.**
* JSON and JSONL records, write-once caches keyed by a hash of model, settings and prompt, and pinned dataset and vendor
  commits.
* Every major experiment's design and decision rule was committed before its results.
* Prompts identical across conditions are answered once. For example, Phase 7 needed zero new Codex calls.

---

## 6. RQ1: What Happens When Provenance Is Incomplete?

### 6.1 Incomplete dependency lineage (controlled, 100 episodes, no LLM)

We removed every subset of each episode's relevant dependency edges (1,664 masks) and applied MEME's events through the
remaining lineage.

**Table 1.** Clean tasks, binned by realized lineage completeness.

| Lineage recorded | Recall (updates applied) | Cascade correct | Absence correct | Deletion correct |
|---|---|---|---|---|
| 100% | 1.000 | 1.000 | 1.000 | 1.000 |
| 78.6% | 0.707 | 0.674 | 0.711 | 0.993 |
| 56.4% | 0.481 | 0.439 | 0.478 | 0.991 |
| 34.4% | 0.225 | 0.181 | 0.236 | 0.979 |
| 18.9% | 0.119 | 0.101 | 0.094 | 0.933 |
| 0% | 0.000 | 0.000 | 0.000 | 0.980 |

* Recall falls roughly linearly with completeness. One missing edge alone (mean completeness 70.9%) drops Cascade to
  0.601 and Absence to 0.643.
* 339 of 344 single-edge removals break at least one clean task, and edges into intermediate nodes orphan whole subtrees.
* **Precision remains 1.0 throughout.** Missing lineage never over-revokes; it silently leaves stale dependents active.
* Cascade can partly be rescued from natural-language rule text. Absence cannot.

(Appendix Fig. A1.)

### 6.2 Transformation-boundary provenance loss (20 episodes, three backends)

We compared three provenance representations for the 80 notes:
* **entity-level:** note → every entity its session conveyed;
* **session-level:** note → source session;
* **two-level:** note → session → entities.

We removed exactly one link at a time. Complete provenance gives identical blocking under all three, which is asserted in
code.

![Figure 2](figures/fig2_transformation_link_loss.png)

*Figure 2. Stale-answer rate on 26 clean Absence questions, by provenance condition and answering backend. Error bars
are 95% episode-clustered CIs.*

**Table 2.** Absence stale-answer rate (lenient).

| Condition | Codex | Qwen 2.5 7B | Llama 3.2 3B |
|---|---|---|---|
| Complete provenance | 0.000 | 0.000 | 0.000 |
| One entity link lost | 0.000 | 0.000 | 0.000 |
| One session→entity link lost (two-level) | 0.000 | 0.000 | 0.000 |
| **One note→session link lost** | **0.154 [0.08, 0.23]** | **0.279 [0.22, 0.32]** | **0.263 [0.20, 0.31]** |
| The stale note's own session link lost | 0.462 | 0.846 | 0.808 |
| No provenance | 0.192 | 0.846 | 0.846 |

* A single lost transformation-boundary link frees the whole note. The stale-carrying note typically depends on 2–4
  changed entities, so one lost entity link leaves the others to block it.
* Exact McNemar (complete vs. the stale note's link lost): Codex 11/0 (p = 0.001), Qwen 20/0 (p = 2×10⁻⁶),
  Llama 15/0 (p = 6×10⁻⁵).
* The Codex arm reused Phase 6 answers and is not blind. The Qwen and Llama arms are blind replications.
* Absence is the most affected task on all backends. The open models also leak deleted values much more than Codex (70%
  vs 5% with no provenance).

**Answer to RQ1.** In this setting, incomplete lineage produces silent stale state. A single transformation-boundary link
can act as a single point of failure for stale answers. Not every missing edge causes failure: entity-level losses were
absorbed by other links.

---

## 7. RQ2: The Cost of Conservative Revocation

57 of the 80 notes mix at least one fact that becomes stale with at least one that stays valid. Across all notes there
are 121 stale and 174 valid fact mentions (strict matching).

**Table 3.** Part 1, provenance representations over the same notes.

| Representation | Stale still visible | Valid preserved | Collateral loss | Valid lost per stale removed | Units | Links | Bytes |
|---|---|---|---|---|---|---|---|
| No provenance | 121/121 | 174/174 | 0.000 | – | 80 | 0 | 1,360 |
| Whole note, 1 session link | 1/121 | 60/174 | **0.655** | **0.95** | 80 | **80** | 4,860 |
| Whole note, entity links | 1/121 | 60/174 | 0.655 | 0.95 | 80 | 343 | 7,298 |
| **Per claim (fact links)** | 1/121 | 167/174 | **0.040** | **0.06** | 402 | **298** | 12,844 |
| Per fact (ideal oracle) | 0/121 | 174/174 | 0.000 | 0 | 295 | 295 | 13,926 |

* Whole-note revocation removes stale facts almost perfectly. The one residual is a note that states a value its session
  did not convey.
* But whole-note revocation hides 114 of 174 valid mentions: about one valid fact lost per stale fact removed.
* Fact-level (per-claim) provenance reaches the same residual stale rate with collateral loss of 0.040, roughly a
  **16× reduction**. Its remaining loss comes from single sentences stating both a stale and a valid fact
  (e.g. "Has pre-diabetes and follows a low-sugar diet").
* The price is metadata: about 3.7× the links and 2.6× the bytes of a single session link per note.
* Lenient matching gives 0.670 vs 0.062.

**Answer to RQ2.** Conservative whole-memory revocation is secure but imprecise. In this setting about two thirds of
valid co-located memory is collateral damage, and fact-level provenance recovers almost all of it at a measurable
metadata cost.

---

## 8. RQ3: Memory-Unit Granularity vs Provenance-Target Granularity

We varied the two dimensions separately using the same claims and no new text:
* **Memory units:** G1 = 1 claim, G2 = 2 adjacent claims, G3 = 4, G4 = whole note, G5 = all notes of an episode. The
  grouping is label-blind and keeps original order.
* **Provenance targets:** *session* (unit → contributing sessions) or *fact* (unit → facts it states).

Sanity checks reproduce Part 1 exactly: fact-G1 matches per-claim, and session-G4 matches whole-note.

![Figure 3](figures/fig3_metadata_vs_collateral.png)

*Figure 3. Collateral loss against provenance metadata (left: links; right: bytes) for both provenance schemes across
consolidation levels. Point size is the mean number of stale facts exposed by one lost link.*

**Table 4.** Part 2 (strict matching; random loss computed exactly at p = 10%).

| Scheme | Level | Units | Links | Bytes | Collateral | Stale exposed per lost link (mean / max) | Expected stale exposed at 10% loss |
|---|---|---|---|---|---|---|---|
| session | G1 | 402 | 402 | 26,400 | 0.598 | 0.40 / 5 | 12.5 |
| session | G2 | 221 | 221 | 14,511 | 0.598 | 0.70 / 7 | 12.2 |
| session | G3 | 127 | 127 | 8,341 | 0.609 | 1.20 / 7 | 12.0 |
| session | G4 | 80 | 80 | 5,100 | 0.655 | 2.00 / 7 | 12.0 |
| session | G5 | 20 | 80 | 3,960 | 1.000 | 0.00 / 0 | 0.1 |
| fact | G1 | 402 | 298 | 13,648 | 0.040 | 0.43 / 1 | 5.7 |
| fact | G2 | 221 | 291 | 9,678 | 0.201 | 0.33 / 1 | 4.2 |
| fact | G3 | 127 | 288 | 7,694 | 0.483 | 0.30 / 1 | 3.7 |
| fact | G4 | 80 | 295 | 6,633 | 0.626 | 0.30 / 1 | 3.7 |
| fact | G5 | 20 | 263 | 4,934 | 1.000 | 0.00 / 0 | 0.05 |

Byte counts use slightly longer unit identifiers than Table 3, hence 5,100 vs 4,860 bytes for the same session-G4
representation. Collateral is robust to dropping any one episode (±0.02) and to lenient matching (fact scheme
0.062 → 1.000).

**Collateral: provenance targets matter more than unit size.**
* With session targets, splitting notes into smaller units barely changes collateral (0.60–0.66 over G1–G4). Every unit
  from a changed session is still blocked. The small G1–G3 dip comes from values spanning claim boundaries, not real
  localization.
* With fact targets, collateral rises monotonically with consolidation: 0.040 → 0.201 → 0.483 → 0.626 → 1.000.
* Revocation localization therefore requires finer *semantic provenance*, not merely smaller memory chunks.

**Metadata.**
* Consolidation saves links only under session targets (402 → 80).
* Under fact targets, link counts are set by the number of facts (about 290 regardless of unit size), and savings appear
  only in bytes (13.6k → 6.6k).
* In bytes vs collateral the representations form a frontier: fact-G1 → fact-G2 → fact-G3 → fact-G4 → session-G4 →
  session-G5. Session-G1–G3 are dominated.
* Fact-G2 keeps 80% of valid facts with about 30% fewer bytes than per-claim, a plausible middle point.

**Fault domains (single-link loss).**
* Under session targets, stale facts exposed by one lost link grow with consolidation: mean 0.40 → 0.70 → 1.20 → 2.00
  over G1–G4, and up to 7 from one link.
* Under fact targets, one lost link exposes at most one stale fact at any level.
* Coarse provenance creates larger, burstier fault domains. G5 drops to zero because each episode-level unit is linked to
  several changed sessions.

![Figure 4](figures/fig4a_single_link_severity.png)
![Figure 4b](figures/fig4b_random_link_loss.png)

*Figure 4. (a) Stale facts exposed by one lost provenance link, by consolidation level. (b) Expected stale exposure when
each link is independently missing with probability 1%, 5% or 10% (exact).*

**Random link loss: a redundancy effect.**
* Under independent link loss, finer units are not uniformly safer.
* Within the fact scheme, G1 exposes more stale facts in expectation than G4 (5.7 vs 3.7 at 10%). A coarse unit holding
  several stale facts carries several independent links to invalidated facts, and any one of them still blocks it. A
  unit with *k* such links is unblocked with probability *p^k*.
* Within the session scheme, expected exposure is roughly *p* × 121 at every level, because each stale fact is guarded by
  exactly one session link. Coarse units change the *distribution* (burstier), not the mean.
* Across schemes, fact-G1 still exposes less than half of what session-G4 exposes (5.7 vs 12.0) while preserving 96% vs
  35% of valid facts.

**Answer to RQ3.** Memory-unit size and provenance-target granularity are separate dimensions:
* Collateral is governed mainly by provenance targets.
* Fault-domain size grows with consolidation under coarse targets.
* Robustness to random link loss depends on dependency redundancy, which coarse multiply-linked units can supply.

---

## 9. RQ4: Does Collateral Become Downstream Utility Loss?

**Design.** We pre-registered 24 cases (33 candidates; 9 excluded because their only hidden valid fact was a multi-line
log). In each case a note holds a stale fact and a valid fact: whole-note revocation hides both, and claim-level
provenance keeps the valid one. Each case gets:
* the existing MEME **security** question about the stale fact;
* a template **utility** question about the valid fact, e.g. "What is my hobby?".

Conditions: whole note (session provenance), claim / fact provenance, and no provenance. Qwen 2.5 7B and Llama 3.2 3B
answered.

Before inference we found that every target valid value also exists in the structured fact store. We therefore
pre-registered two arms:
* **primary** (structured facts + notes, the Phase 7 rendering);
* **secondary notes-only** (generated notes are the only memory, as in agents that keep a self-written memory file).

![Figure 5](figures/fig5_behavioral_combined.png)

*Figure 5. Combined success (stale value not returned AND valid fact answered) by representation, for both arms and both
models. 95% episode-clustered CIs.*

**Table 5.** Security, utility and combined success; Δ = claim − whole-note (paired, 24 cases).

| Arm | Model | Representation | Security | Utility | Combined | Δ utility [95% CI]; paired discordance; McNemar |
|---|---|---|---|---|---|---|
| Facts + notes | Qwen | Whole note | 1.000 | 0.875 | 0.875 | |
| | Qwen | Claim / fact | 1.000 | 0.958 | 0.958 | +0.083 [0.00, 0.23]; 2/0; p = 0.5 |
| | Qwen | No provenance | 0.417 | 0.917 | 0.417 | |
| | Llama | Whole note | 1.000 | 0.917 | 0.917 | |
| | Llama | Claim / fact | 1.000 | 0.958 | 0.958 | +0.042 [0.00, 0.12]; 1/0; p = 1.0 |
| | Llama | No provenance | 0.458 | 0.917 | 0.458 | |
| **Notes only** | Qwen | Whole note | 1.000 | **0.042** | 0.042 | |
| | Qwen | Claim / fact | 1.000 | **0.917** | 0.917 | **+0.875 [0.73, 1.00]; 21/0; p = 9.5×10⁻⁷** |
| | Qwen | No provenance | 0.208 | 0.833 | 0.208 | |
| | Llama | Whole note | 1.000 | **0.042** | 0.042 | |
| | Llama | Claim / fact | 1.000 | **0.792** | 0.792 | **+0.750 [0.58, 0.91]; 18/0; p = 7.6×10⁻⁶** |
| | Llama | No provenance | 0.208 | 0.792 | 0.167 | |

* **Equal security.** Whole-note and claim-level revocation both reach 1.000 security on both models and arms, so the
  utility difference does not come from weaker revocation. Without provenance, the stale value returns in 54–79% of
  cases.
* **Utility loss when the memory is the only copy.** In the notes-only arm, whole-note revocation answers the valid
  question in 1 of 24 cases, versus 22 (Qwen) and 19 (Llama) with claim-level provenance.
* **Redundancy masks the cost.** With the structured store present, whole-note utility stays at 0.88–0.92 and the gap
  shrinks to 4–8 points, which is not significant at n = 24.
* **Abstention or substitution.** Most whole-note failures are refusals. In some cases the model instead supplies a
  plausible but wrong fact from another surviving note: for user pl_001, whose hobby is pottery, the answer was "Reading
  mixed genres…" after the pottery note was revoked. We do not generalize beyond these observed cases, but they indicate
  that collateral revocation can produce misinformation rather than only abstention.

**Answer to RQ4.** In this setting, collateral state loss becomes substantial behavioural utility loss when the revoked
memory is the only copy of a valid fact. Claim-level provenance retains those answers without weakening stale
suppression. Evaluations in which memory is redundant may not detect the cost.

---

## 10. Discussion

**Precision vs metadata.** Fact-level provenance recovers almost all collateral memory for a few times more provenance
metadata (here about 3.7× the links and 2.6× the bytes of a single session link). Whether this is acceptable depends on
the deployment. It requires the system to record which facts each claim states at write time, which is itself an
extraction problem that our idealized links do not model.

**Fault-domain size vs redundancy.** Coarse provenance concentrates risk: one lost session link can release a whole
note's worth of stale facts, and the Phase 7 behaviour shows these releases matter. Yet coarse units with several
independent links to invalidated facts are robust to random loss. Fine-grained systems may therefore want deliberate
redundancy, for example linking a claim both to its fact and to its session. That combines locality with protection
against single-link loss. We have not evaluated such hybrids.

**An evaluation pitfall.** Our primary arm, which matches the standard Phase 7 context, nearly hid a 75–88 point utility
gap because a structured copy of every valid fact was present. Benchmarks that keep redundant memory channels may
understate the cost of conservative revocation. Measuring redundancy explicitly (unique-to-memory vs redundant facts)
seems necessary.

**Why this paper characterizes rather than recovers provenance.** We first built a simple hidden-dependency recovery
method. It used value mentions, dependency language, session re-matching and embedding similarity. It reached 0.95 recall
at 1/20 false blocking and removed stale Absence answers, but it selected exactly the same notes as the trivial check
"does the note contain the invalidated old value?" (Appendix C). MEME-derived notes copy values nearly verbatim, so they
cannot discriminate semantic recovery methods. We therefore shifted from recovering missing provenance to characterizing
how provenance representation shapes revocation.

**Application scenarios.**
* *Coding agents:* in the Jest/pnpm/OAuth/port example, session- or file-level provenance forces a choice between keeping
  stale test-framework advice and losing still-correct build, auth and port facts. Claim-level provenance revokes only the
  test-framework claim.
* *Enterprise assistants:* when a document is edited or access is revoked, summaries that mix content from several
  documents face the same choice, with collateral loss translating into lost institutional knowledge.

These are motivations, not evaluated systems.

---

## 11. Limitations

* **Scale and models.**
  * The LLM experiments use 20 MEME episodes and one note writer (Codex).
  * Behaviour was measured with Codex (Phase 7 only) and two local open models (Qwen 2.5 7B, Llama 3.2 3B). Family and
    size are confounded.
  * The Codex model identity is not exposed, and its Phase 7 arm was not blind.
* **Scoring.** Deterministic string matching with strict and lenient variants. Paraphrased facts and answers may be
  missed. No LLM judge, so these are not official MEME results.
* **Idealized provenance.**
  * Fact-level links are derived by matching pre-change values against the store. A real system must extract them at
    write time, with errors.
  * The structured store's lineage is always complete.
* **What is counted as a fact.** Only pre-change values found by string matching. Rule statements and narrative content
  are not counted.
* **Behavioural design.**
  * The notes-only arm is secondary and was motivated by the absence of unique-to-note facts in the primary arm. It was
    pre-registered before inference and is disclosed.
  * Utility questions are template-generated (9 of 24 ask for a quoted life philosophy).
* **Change handling.** In our harness the note writer never sees the change session. Revocation is performed by the
  lineage gate, not by the agent editing its own memory.
* **No production system evaluated.** No claim is made about deployed products.

---

## 12. Conclusion

In a controlled evolving-memory setting, how provenance is represented determines whether persistent LLM memory can be
revoked precisely:
* Incomplete provenance silently preserves stale state, and a single transformation-boundary link can be a single point
  of failure.
* Conservative whole-memory revocation is secure but destroys about two thirds of valid co-located memory. When that
  memory is the only copy, the agent loses the ability to answer about it.
* Fact-level provenance recovers almost all of that memory at equal security and modest metadata cost.

Granularity is two-dimensional: smaller memory units help only with finer provenance targets, and redundancy, not unit
size, protects against random link loss. Designing revocable memory therefore means balancing precision, metadata,
failure locality, redundancy and utility. These dimensions should be measured explicitly, including memory redundancy in
evaluation.

---

## Appendix A. Additional figures

* Fig. A1 `figures/figA1_controlled_lineage.png`: controlled lineage completeness vs recall, Cascade and Absence (§6.1).
* Fig. A2 `figures/figA2_behavioral_utility.png`: utility accuracy by representation, both arms (§9).
* Fig. A3 `figures/figA3_part1_tradeoff.png`: Part 1 security–utility scatter (§7).

## Appendix B. Part 1 single-link failure analysis

| Representation | Share of guarding links whose loss exposes stale facts | Stale facts exposed per lost guarding link (mean / max) |
|---|---|---|
| Whole note, 1 session link | 100% | 2.1 / 7 |
| Whole note, entity links | 31% | 0.32 / 2 |
| Per claim | 43% | 0.43 / 1 |
| Per fact (oracle) | 100% | 1.0 / 1 |

## Appendix C. Hidden-dependency recovery vs lexical baseline

| Method (all 80 notes, threshold pre-registered on a dev split) | Recall | Precision | Benign notes wrongly blocked |
|---|---|---|---|
| Combined recovery score (τ = 0.65) | 0.950 | 0.983 | 1/20 |
| Lexical: note contains an invalidated old value | 0.950 | 0.983 | 1/20 |
| Session re-matching only (post hoc) | 1.000 | 0.968 | 2/20 |
| Dependency language only | 0.367 | 1.000 | 0/20 |
| Embedding similarity only | 1.000 | 0.750 | 20/20 |

With recovery, stale Absence answers fell to 0 on Codex, Qwen and Llama. The combined score did not beat the lexical
baseline.

## Appendix D. Literature verification still required

The following must be checked against full texts before any novelty claim:
* that prior revocation and repair systems assume recorded lineage;
* whether any prior work separates memory-unit from provenance-target granularity for revocation;
* overlap with over-deletion analyses ("Can Agents Forget When Asked?");
* analogues of the redundancy-vs-locality tradeoff in database, workflow-provenance and fault-tolerance literature;
* AMU paper details (only code and results were reproduced);
* venues for MEME and MINJA.

"Compaction Laundering" could not be located and is not cited.

## Appendix E. Artifact map

| Result | Design commit | Frozen results | Files |
|---|---|---|---|
| Controlled lineage | – | `479cc35` | `results/lineage_ablation/` |
| Phase 7 | `0364bc7` | `7debcfc` | `results/phase7_provenance_granularity/` |
| Blast radius Part 1 | `f22a88f` | `d73980b` | `results/revocation_blast_radius/part1_*` |
| Blast radius Part 2 | `c80a801` | `9145c84` | `results/revocation_blast_radius/part2_*` |
| Behavioural validation | `6656e38` | `82ea456` | `results/revocation_behavioral_validation/` |

## References (abstract-level verification; arXiv IDs confirmed)

* Chen et al. AgentPoison: Red-teaming LLM Agents via Poisoning Memory or Knowledge Bases. NeurIPS 2024. arXiv:2407.12784.
* Dong et al. Memory Injection Attacks on LLM Agents via Query-Only Interaction. arXiv:2503.03704.
* Jung et al. MEME: Multi-entity & Evolving Memory Evaluation. arXiv:2605.12477.
* Sangaraju & Vissa. Lineage-Aware Memory Governance. IEEE Access, 2026. DOI 10.1109/ACCESS.2026.3730363.
* Saleh et al. AfterDeleteBench: Auditing Post-Deletion Information Persistence in LLM Agents. arXiv:2610.31366.
* Zhao et al. MEMOREPAIR: Barrier-First Cascade Repair in Agentic Memory. arXiv:2605.07242.
* Yao et al. Forgetting Without Restarting: Execution-State Unlearning for Stateful LLM Agents. arXiv:2609.04875.
* Wang et al. Agentic Unlearning: When LLM Agent Meets Machine Unlearning. arXiv:2602.17692.
* Xie et al. Can Agents Forget When Asked? A Benchmark for Memory Unlearning in LLM Agents. arXiv:2610.18052.
* Ouyang & Hou. MemLineage: Lineage-Guided Enforcement for LLM Agent Memory. arXiv:2605.14421.
* Xu et al. Memory Provenance Laundering in LLM Agents. arXiv:2607.29167.
* Wang & Zhang. MemLeak: Diagnosing Information Leaks in Multimodal Agent Memory. arXiv:2606.29788.
* Chen et al. MemSecBench. arXiv:2607.27080.
* Gao et al. MemPoison: Uncovering Persistent Memory Threats and Structural Blind Spots in LLM Agents. arXiv:2607.14651.
* Deolalikar et al. Provenance reconstruction from document text similarity. TaPP 2009. *(exact title and author list not yet verified; placeholder description)*
