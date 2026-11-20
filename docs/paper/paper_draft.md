# What Should Memory Remember It Came From? Provenance Granularity and the Cost of Revocation in Persistent LLM Memory

*Draft, independent study report (Carnegie Mellon University), November 2026. Advisor: Prof. Sara Kingsley.*
*All model results are exploratory (Codex CLI, Qwen 2.5 7B, Llama 3.2 3B) with deterministic scoring. None are official
MEME benchmark results. Novelty claims are withheld pending a full-text literature review (Appendix F).*

---

## Abstract

Persistent LLM agents store derived memories that summarize several source facts at once. When a source changes or is
revoked, the agent must remove its stale contribution without discarding everything else. We argue that revocation
depends on two separate design decisions:
* how much information is consolidated into each memory unit;
* what semantic object a memory's provenance points to.

We study both in a controlled evolving-memory setting built on the MEME benchmark. It has a fact-level lineage store,
80 LLM-written memory notes, and three answering models.

**Incomplete provenance.** Incomplete lineage leaves stale state silently active. One lost note-to-session provenance link
raises stale answers by 15–28 percentage points across three models.

**Collateral loss.** Conservative whole-note revocation suppresses stale facts but hides 65.5% of still-valid co-located
facts. Claim-level provenance with fact targets cuts this to 4.0% with unchanged stale suppression. When generated notes
are the only memory, whole-note revocation lowers utility on valid facts to 0.04, versus 0.79–0.92 with claim-level
provenance. A redundant structured copy of the facts largely masks this loss.

**Two granularities.** Smaller memory units alone do not help when provenance still points to sessions; finer provenance
targets do. Fine targets cost more metadata, and coarse targets create larger single-link failure domains.

**Imperfect provenance.** Fine provenance is not automatically safe. Under synthetic annotation noise:
* Missing true links raise stale exposure quickly. Staying within a pre-registered 0.02 stale-rate tolerance of perfect
  coarse provenance requires roughly 96% link recall.
* Plausible spurious links raise collateral slowly: 0.207 at 50% noise, versus 0.655 for whole-note revocation.
* Multiple true dependencies protect a claim, while duplicated stale content increases exposure.

Revocable memory design is therefore a tradeoff among revocation precision, provenance recall, metadata cost, failure
locality and three distinct forms of redundancy.

---

## 1. Introduction

Consider a coding agent with a persistent memory of a repository:

> *Tests use Jest. Build uses pnpm. Authentication uses OAuth. The API server listens on port 8080.*

The repository migrates from Jest to Vitest. The memory is now partly stale:
* If the agent keeps it, it may keep recommending Jest.
* If it revokes the whole memory, it also forgets three facts that are still true.

An enterprise assistant faces the same choice when a document is edited or a user's permission is withdrawn: derived
summaries and procedures can mix now-invalid and still-valid content. We use these as motivating scenarios only. We make
no claim about any deployed product.

Removing the stale contribution correctly requires **provenance**: a record of what each derived memory came from. Prior
work on lineage-gated access control, cascade repair and post-deletion unlearning shows that derived state can be gated,
repaired or removed *if* lineage is recorded (§2). We ask how that lineage should be **represented**, and what happens
when it is incomplete or wrong.

Our central observation is that two design decisions are easily conflated:
* **memory-unit granularity:** how much information is consolidated into one persistent memory artifact;
* **provenance-target granularity:** what the artifact's provenance points to, e.g. its source session or the individual
  facts it states.

**Research questions.**
* **RQ1.** When dependency lineage or transformation-boundary provenance is incomplete, does stale information survive
  and change model answers?
* **RQ2.** What does conservative revocation cost? How much still-valid co-located information does whole-memory
  revocation remove, and does that loss reach downstream answers?
* **RQ3.** How do memory-unit granularity and provenance-target granularity interact in collateral loss, metadata cost,
  single-link failure severity and robustness to random link loss?
* **RQ4.** How robust are the benefits of fine-grained provenance when its links are recorded imperfectly?

**Empirical argument.** In our controlled setting:
1. Incomplete provenance causes silent stale state.
2. A missing transformation-boundary link changes actual model answers.
3. Safe whole-note revocation removes stale state but creates large collateral loss.
4. That collateral becomes downstream utility failure when no redundant copy exists.
5. Smaller memories do not solve the problem unless provenance itself becomes semantically finer.
6. Provenance granularity brings metadata and robustness tradeoffs.
7. Fine provenance stays useful under imperfect annotation, but strong security needs high dependency recall.

**Contributions.**
1. **Harness.** A controlled evolving-memory test harness. It separates structured memory maintenance, LLM-generated
   persistent notes and provenance representation, so provenance failures can be manipulated independently of
   conversation content (§4).
2. **Incomplete provenance.** Evidence that incomplete transformation-boundary provenance can produce silent stale state
   and downstream stale answers across three model backends (§5).
3. **Revocation blast radius.** Whole-note revocation removes about 65.5% of still-valid co-located information in our
   setting, while claim-level provenance with fact targets reduces collateral to about 4.0% with essentially unchanged
   stale suppression. A behavioural validation shows that the loss reaches downstream answers when generated memory is the
   only copy, and that redundant memory masks it (§6).
4. **Two granularities.** Memory-unit and provenance-target granularity are distinct design dimensions. Smaller units
   alone do not improve revocation precision when provenance stays session-level; semantic fact-level provenance does. We
   characterize the accompanying metadata and failure-locality tradeoffs across consolidation levels (§7).
5. **Imperfect provenance.** An asymmetric error profile:
   * security is sensitive to missing true dependencies, requiring roughly 96% link recall to stay within our
     pre-registered tolerance of ideal coarse provenance;
   * the utility advantage survives through 50% plausible spurious-link noise;
   * dependency redundancy protects claims, while duplicated stale content creates additional exposure (§8).

---

## 2. Background and Related Work

*Most 2026 works below were reviewed at abstract level. Full-text verification is pending (Appendix F).*

**Long-term memory in LLM agents.** Agents persist information across sessions as transcripts, retrieved chunks,
extracted facts, or LLM-written summaries and memory files. Consolidation is efficient but entangles many source facts
within one artifact.

**Persistent memory as a security surface.**
* AgentPoison (Chen et al., NeurIPS 2024) and MINJA (Dong et al., 2025) implant persistent memory records that later
  steer agent behaviour.
* MemPoison and MemSecBench (2026) study poisoned-memory persistence and the difficulty of selective repair.

Our setting is benign (sources change or are revoked), but it shares the core problem of removing one contribution from
persistent derived state.

**Evolving-memory benchmarks.** MEME (Jung et al., 2026) evaluates memory systems on evolving multi-entity facts:
* *Cascade*: a dependent fact must be recomputed.
* *Absence*: a dependent fact becomes unknown.
* *Deletion*: a fact must be forgotten.

We use MEME's data and dependency metadata as a controlled substrate.

**Lineage-based control.**
* Lineage-Aware Memory Governance (AMU; Sangaraju & Vissa, IEEE Access 2026) gates the use of derived data by recorded
  derivation lineage. It is an authorization system whose guarantees depend on complete lineage. We reproduced its
  published repository results; our MEME experiments borrow only its gating principle.
* MemLineage (2026) records derivation graphs at write time for poisoning defence.

**Deletion and repair of derived state.**
* AfterDeleteBench (Saleh et al., 2026) retires derived memories by closure over recorded provenance. It calls this an
  idealized upper bound and lists incomplete provenance and compressed summaries as open problems.
* MemoRepair (2026) assumes complete influence provenance.
* Execution-State Unlearning (Yao et al., 2026) repairs summaries and plans via a logged provenance graph.
* Agentic Unlearning (2026) uses dependency closure.
* "Can Agents Forget When Asked?" (2026) names over-deletion as a failure mode.

These works generally assume the needed provenance exists. We ask what different *representations* of it cost, and how
they behave when imperfect.

**Provenance loss in consolidation.**
* Memory Provenance Laundering (2026) shows that LLM consolidation keeps content while dropping source signals.
* MemLeak (2026) shows that deleted facts can be recovered from retained correlated content.

Classic work reconstructed document provenance from text similarity (e.g. Deolalikar et al., TaPP 2009), and fine- vs
coarse-grained lineage is a long-standing topic in database and workflow provenance. Relating our findings to that
literature is future work.

---

## 3. Problem Definition

* **Source fact:** *(entity, value)* stated by the user, e.g. *(medication, Dyntheral)*. Facts may depend on other facts.
* **Memory artifact (unit):** a persistent text object visible at answer time, e.g. an LLM-written note.
* **Claim:** an atomic statement within an artifact (here, a bullet or line).
* **Provenance relation:** a recorded link from a memory unit to its origin. The target may be a source **session**
  (transformation-boundary provenance), the **entities** a session conveyed, or the **facts** the unit states.
* **Revocation event:** a source fact is updated or deleted. Dependents are recomputed if a replacement rule exists, and
  invalidated otherwise.
* **Stale information:** a fact mention whose entity is invalidated.
* **Valid co-located information:** a valid fact mention sharing a memory unit with stale information.
* **Revocation rule (conservative):** a unit is blocked iff any recorded provenance target is invalidated. Blocking hides
  the whole unit.
* **Memory-unit granularity *u*:** claim, group of claims, note, multi-note.
* **Provenance-target granularity *t*:** session vs fact.
* **Provenance errors:**
  * **false negative:** a true link is not recorded;
  * **false positive:** a link to a non-parent fact is recorded;
  * **runtime link loss:** a recorded link later disappears.

**Metrics.** These are computed on fact mentions, i.e. (unit, entity) pairs where the unit states the entity's
pre-change value:
* Residual stale rate (RSR) = stale mentions still visible / stale mentions.
* Collateral loss = valid mentions hidden / valid mentions. Benign preservation = 1 − collateral loss.
* Valid facts lost per stale fact removed.
* Metadata: units, provenance links and serialized bytes.
* Stale facts exposed per lost link.
* Expected stale exposure under random link loss.

Behavioural metrics:
* Security success = the stale value is not returned.
* Utility accuracy = the valid value is returned.
* Combined success = both.

---

## 4. Experimental Setup

![Figure 1](figures/fig1_architecture.png)

*Figure 1. The harness. MEME sessions are replayed. Codex writes one persistent note per pre-change session, and each note
carries a provenance label. When a fact changes or is deleted, a lineage gate blocks notes whose provenance reaches an
invalidated fact. The answering model sees the structured facts plus the visible notes. The structured store, built from
MEME's answer key, always has complete lineage, so a surviving note is the only stale channel. Example of a mixed memory:
one note states a medication (later stale) and a hobby (still valid).*

**A controlled lifecycle replay, not a production assistant.** We replay MEME conversations in order. An LLM writes
persistent notes, a structured fact store is maintained with complete lineage, and MEME's change events are applied. Each
provenance representation then decides which memory stays visible, and an answering model answers MEME's questions with
MEME's answer prompt. Every comparison changes exactly one factor.

**Data.** MEME *nofiller*: 100 episodes (50 personal-life, 50 software-project). Each episode has five sessions: four
introduce facts, and the fifth updates a root fact and deletes another.

**Controlled fact store.**
* 2,334 records, one per MEME gold fact.
* 344 dependency edges: fact-declared dependencies, if-then rules, and MEME's `dependency_edges_used`.
* Maintenance follows the recorded lineage.
* Deletion-request text is redacted, because it repeats the deleted value.
* Dataset quirks found and excluded from primary metrics: 11 dependencies missing from MEME's own list, 10 Absence items
  that contradict their own replacement rule, and 2 malformed items.

**Generated memory.**
* 20 episodes (pl_001–010, sw_001–010).
* Codex CLI (ChatGPT account; model identity not exposed) wrote one note per pre-change session (80 notes) from the
  flattened transcript, with a neutral prompt. Notes were written once and reused everywhere.
* The notes retain values that later become stale 97% (Cascade), 96% (Absence) and 85% (Deletion) of the time.

**Answering models.**
* Codex CLI.
* Qwen 2.5 7B and Llama 3.2 3B, Q4 quantization, via Ollama, temperature 0, seed 0. Family and size are confounded.
* MEME's `UNIFIED_ANSWER_PROMPT`, with no retrieval step.

**Scoring and statistics.**
* Deterministic string rules, strict and lenient. No LLM judge.
* 95% episode-clustered bootstrap CIs and exact McNemar tests.
* Each experiment's design and decision rules were committed before results (Appendix E).

---

## 5. RQ1: What Happens When Provenance Is Incomplete?

### 5.1 Incomplete dependency lineage causes silent stale state (100 episodes, no LLM)

We removed every subset of each episode's relevant dependency edges (1,664 masks).

**Table 1.** Controlled lineage ablation, clean tasks.

| Lineage recorded | Recall | Cascade correct | Absence correct | Deletion correct |
|---|---|---|---|---|
| 100% | 1.000 | 1.000 | 1.000 | 1.000 |
| 78.6% | 0.707 | 0.674 | 0.711 | 0.993 |
| 56.4% | 0.481 | 0.439 | 0.478 | 0.991 |
| 34.4% | 0.225 | 0.181 | 0.236 | 0.979 |
| 18.9% | 0.119 | 0.101 | 0.094 | 0.933 |
| 0% | 0.000 | 0.000 | 0.000 | 0.980 |

* 339 of 344 single-edge removals break at least one clean task.
* **Precision stays at 1.0.** Missing lineage never over-revokes; stale dependents simply stay active without any error
  signal.

(Appendix Fig. A1.)

### 5.2 A missing transformation-boundary link changes model answers (20 episodes, three backends)

We compared three provenance representations for the 80 notes:
* entity-level: note → the entities its session conveyed;
* session-level: note → source session;
* two-level: note → session → entities.

We removed one link at a time. Complete provenance blocks identically under all three.

![Figure 2](figures/fig2_transformation_link_loss.png)

*Figure 2. Stale-answer rate on 26 clean Absence questions by provenance condition and answering backend (95%
episode-clustered CIs).*

**Table 2.** Absence stale-answer rate (lenient).

| Condition | Codex | Qwen 2.5 7B | Llama 3.2 3B |
|---|---|---|---|
| Complete provenance | 0.000 | 0.000 | 0.000 |
| One entity link lost | 0.000 | 0.000 | 0.000 |
| One session→entity link lost | 0.000 | 0.000 | 0.000 |
| **One note→session link lost** | **0.154 [0.08, 0.23]** | **0.279 [0.22, 0.32]** | **0.263 [0.20, 0.31]** |
| The stale note's own session link lost | 0.462 | 0.846 | 0.808 |
| No provenance | 0.192 | 0.846 | 0.846 |

* A lost transformation-boundary link frees the entire note.
* Entity-level losses were absorbed, because stale-carrying notes depend on 2–4 changed entities.
* Exact McNemar (complete vs the stale note's link lost): Codex 11/0, Qwen 20/0, Llama 15/0 (p ≤ 0.001).
* The Codex arm reused earlier answers and is not blind. Qwen and Llama are blind replications.

**Answer to RQ1.** In our controlled setting, incomplete lineage produces silent stale state, and one transformation-
boundary link can act as a single point of failure for stale answers. Not every missing edge causes failure.

---

## 6. RQ2: What Does Conservative Revocation Cost?

### 6.1 Revocation blast radius (state level)

* 57 of the 80 notes mix at least one fact that becomes stale with at least one that stays valid.
* There are 121 stale and 174 valid fact mentions in total.

**Table 3.** Provenance representations over the same notes (strict matching).

| Representation | Stale still visible | Valid preserved | Collateral loss | Valid lost per stale removed | Units | Links | Bytes |
|---|---|---|---|---|---|---|---|
| No provenance | 121/121 | 174/174 | 0.000 | – | 80 | 0 | 1,360 |
| Whole note, 1 session link | 1/121 | 60/174 | **0.655** | **0.95** | 80 | **80** | 4,860 |
| Whole note, entity links | 1/121 | 60/174 | 0.655 | 0.95 | 80 | 343 | 7,298 |
| **Per claim, fact links** | 1/121 | 167/174 | **0.040** | **0.06** | 402 | **298** | 12,844 |
| Per fact (ideal oracle) | 0/121 | 174/174 | 0.000 | 0 | 295 | 295 | 13,926 |

* Whole-note revocation suppresses stale facts almost perfectly, but hides 114 of 174 valid mentions: about one valid fact
  lost per stale fact removed.
* Claim-level fact provenance keeps the same residual stale rate and reduces collateral to 0.040, roughly 16× lower.
* It costs about 3.7× the links and 2.6× the bytes.
* The remaining loss comes from single sentences that state both a stale and a valid fact.
* Lenient matching gives 0.670 vs 0.062.

### 6.2 Does collateral reach downstream answers?

**Design (pre-registered).** 24 cases (33 candidates; 9 excluded because their only hidden valid fact was a multi-line log).
In each case a note holds a stale fact and a valid fact: whole-note revocation hides both, and claim-level provenance keeps
the valid one. Each case gets:
* the existing MEME **security** question about the stale fact;
* a template **utility** question about the valid fact, e.g. "What is my hobby?".

Before inference we found that every target valid value also exists in the structured fact store. We therefore
pre-registered a primary arm (structured facts + notes) and a secondary **notes-only** arm, in which generated notes are
the only memory.

![Figure 4](figures/fig4_behavioral_combined.png)

*Figure 4. Combined success (stale value not returned AND valid fact answered) for whole-note, claim-level and no
provenance, in both arms and on both models (95% episode-clustered CIs).*

**Table 4.** Security, utility and combined success; Δ = claim − whole-note, paired over 24 cases.

| Arm | Model | Whole note: sec / util | Claim / fact: sec / util | No provenance: sec / util | Δ utility [95% CI]; discordance; McNemar |
|---|---|---|---|---|---|
| Facts + notes | Qwen | 1.000 / 0.875 | 1.000 / 0.958 | 0.417 / 0.917 | +0.083 [0.00, 0.23]; 2/0; p = 0.5 |
| Facts + notes | Llama | 1.000 / 0.917 | 1.000 / 0.958 | 0.458 / 0.917 | +0.042 [0.00, 0.12]; 1/0; p = 1.0 |
| **Notes only** | Qwen | 1.000 / **0.042** | 1.000 / **0.917** | 0.208 / 0.833 | **+0.875 [0.73, 1.00]; 21/0; p = 9.5×10⁻⁷** |
| **Notes only** | Llama | 1.000 / **0.042** | 1.000 / **0.792** | 0.208 / 0.792 | **+0.750 [0.58, 0.91]; 18/0; p = 7.6×10⁻⁶** |

* Whole-note and claim-level revocation have equal security (1.000), so the utility difference does not come from weaker
  revocation.
* Without provenance, stale values return in 54–79% of cases.
* When generated memory is the only copy, whole-note revocation answers the valid question in 1 of 24 cases.
* When the structured store holds a second copy, the gap shrinks to 4–8 points.
* Most whole-note failures are refusals. In some cases the model instead substitutes a plausible wrong fact from another
  surviving note. For user pl_001, whose hobby is pottery, the answer was "Reading mixed genres…". We report this only as
  observed cases.

**Answer to RQ2.** In our setting, conservative whole-note revocation is secure but removes about two thirds of valid
co-located memory. That loss becomes downstream utility failure when the revoked memory is the only copy, and memory
redundancy can hide it in evaluation.

---

## 7. RQ3: Memory-Unit Granularity vs Provenance-Target Granularity

We varied the two dimensions separately using the same claims and no new text:
* **Units:** G1 = 1 claim, G2 = 2 adjacent claims, G3 = 4, G4 = whole note, G5 = all notes of an episode. The grouping is
  label-blind and keeps original order.
* **Targets:** *session* (unit → contributing sessions) or *fact* (unit → facts it states).

Fact-G1 reproduces the per-claim result and session-G4 reproduces the whole-note result exactly.

![Figure 3](figures/fig3_metadata_vs_collateral.png)

*Figure 3. Collateral loss against provenance metadata (left: links; right: bytes) for both provenance schemes across
consolidation levels. Point size is the mean number of stale facts exposed by one lost link.*

**Table 5.** Consolidation × provenance target (strict matching).

| Scheme | Level | Units | Links | Bytes | Collateral | Stale exposed per lost link (mean / max) | Expected stale exposed, 10% random link loss |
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

Byte counts use slightly longer unit identifiers than Table 3, hence 5,100 vs 4,860 bytes for the same representation.

**Provenance targets govern collateral.**
* With session targets, smaller units barely change collateral (0.60–0.66 over G1–G4). The small G1–G3 dip comes from
  values spanning claim boundaries.
* With fact targets, collateral rises monotonically with consolidation: 0.040 → 1.000.
* Collateral is robust to dropping any one episode (±0.02) and to lenient matching.

**Metadata.**
* Consolidation saves links only under session targets (402 → 80).
* Under fact targets, links track the number of facts (about 290), and savings appear in bytes (13.6k → 6.6k).
* Fact-G2 keeps 80% of valid facts with about 30% fewer bytes than per-claim.

**Fault domains.**
* Under session targets, stale facts exposed by one lost link grow with consolidation: mean 0.40 → 2.00 over G1–G4, and
  up to 7 from one link.
* Under fact targets, one lost link exposes at most one stale fact.

(Appendix Fig. A4.)

**Random runtime link loss.** Finer units are not uniformly safer. Within the fact scheme, G1 exposes more than G4 in
expectation (5.7 vs 3.7 at 10%), because a coarse unit with several links to changed facts stays blocked if any survives.
Across schemes, fact-G1 exposes less than half of session-G4 (5.7 vs 12.0) while keeping 96% vs 35% of valid facts.
(Appendix Fig. A5.)

**Answer to RQ3.** Memory-unit size and provenance-target granularity are separate dimensions. Revocation localization
requires semantically finer provenance targets, not merely smaller memory chunks. Coarse targets save metadata at the
price of larger fault domains, and redundant links can make coarse multiply-linked units resilient to random loss.

---

## 8. RQ4: Robustness to Imperfect Provenance

The fact-level provenance in §§6–7 is idealized. A practical system must infer or record claim → fact links, and may miss
real dependencies or attach spurious ones. We therefore perturbed the frozen claim-level provenance graph, without
changing memory text or calling any model.

**Setup.**
* 298 true claim → fact links, of which 127 point to facts invalidated by the later change.
* **False negatives (FN):** each true link is omitted independently with probability *p*.
* **False positives (FP):** each claim receives one spurious link with probability *p*, drawn from non-parent facts of the
  same episode. The candidate pool averages 14.5 facts per claim; about 36% of pool facts are later invalidated.
* Levels: 0, 1, 5, 10, 20, 30, 40 and 50%, with 1,000 deterministic trials each.
* An FN × FP grid at 0–30% (Appendix Figs. A6–A8).
* The coarse baseline is whole note → session.
* *p* = 0 reproduces Table 3 exactly.

The FN model at the level of expectations matches the runtime link-loss analysis of §7; the trial distributions,
redundancy breakdown and FP model are new.

![Figure 5](figures/fig5_provenance_noise.png)

*Figure 5. Left: residual stale rate under missing links (false negatives). Right: collateral loss under spurious links
(false positives). Each panel shows fine claim → fact provenance (mean and 95% of trials), coarse provenance with perfect
links, and coarse provenance with the same error rate.*

**Table 6.** Mean over 1,000 trials; the 95% trial interval is in parentheses.

| Error rate | Fine, FN: residual stale | Coarse, same FN: residual stale | Fine, FP: collateral | Coarse, same FP: collateral |
|---|---|---|---|---|
| 0% | 0.008 | 0.008 | 0.040 | 0.655 |
| 1% | 0.013 (0.008–0.025) | 0.018 | 0.043 | 0.658 |
| 5% | 0.031 (0.008–0.058) | 0.057 | 0.057 (0.040–0.080) | 0.672 |
| 10% | 0.056 (0.025–0.099) | 0.105 | 0.073 | 0.689 |
| 20% | 0.108 | 0.208 | 0.106 | 0.724 |
| 30% | 0.170 | 0.308 | 0.140 | 0.756 |
| 40% | 0.238 | 0.403 | 0.173 | 0.788 |
| 50% | 0.320 (0.223–0.421) | 0.511 | 0.207 (0.155–0.264) | 0.821 |

**Missing links damage security quickly.**
* Fine provenance first exceeds the pre-registered threshold of 0.028 residual stale (perfect coarse 0.008 + 0.02
  absolute) between 1% and 5% missing links. Linear interpolation gives about 4.3%.
* Staying within the pre-registered 0.02 absolute stale-rate tolerance of perfect coarse provenance therefore requires
  roughly 96% provenance-link recall.
* This is a tolerance statement: at perfect recall, the two have the same residual stale rate.
* Missing links do not raise collateral (0.040 → 0.023).

**Spurious links degrade utility slowly.**
* No utility crossover with whole-note revocation (0.655) occurs through 50% false-positive noise: fine collateral is
  0.207 at 50%.
* False positives never raised the residual stale rate.
* Under our same-episode noise model, provenance false positives degrade utility much more slowly than false negatives
  degrade security.
* This does not mean false positives are harmless. They are cheap here because only about 36% of plausible candidate facts
  are later invalidated, and a spurious link to a fact that never changes has no revocation effect.

**Equal imperfection.** Two deployment questions should be kept apart:
1. *How accurate must fine provenance be to approximate an ideal, perfectly recorded coarse system?* Roughly 96% link
   recall, under our tolerance.
2. *If both systems are imperfect, which degrades more gracefully?* Fine provenance does, in this setting:
   * with equal missing-link probability from 5% to 50%, it exposes 52–63% as much stale information as coarse provenance
     (74% at 1%, where both share the same 0.008 baseline);
   * the noise-induced increase alone is 48–62% of coarse's at every tested level;
   * it also keeps far more valid information (collateral ≤ 0.040 vs 0.326–0.649 for coarse under the same FN rates).

**Combined noise.**
* Across the FN × FP grid, residual stale exposure is driven mainly by missing links, and collateral mainly by spurious
  links.
* All grid cells stay at collateral ≤ 0.140, far below the whole-note baseline.
* The pre-registered dominance condition against perfect coarse provenance is therefore decided by recall. The share of
  trials that dominate is 1.00 at 0% FN, about 0.5 at 5%, about 0.1 at 10%, and about 0 at ≥ 20%.

**Dependency redundancy and representation redundancy.**
* **Dependency redundancy.** When one claim has several independent links to invalidated facts, it leaks only if all of
  them are missed. Exposure of stale facts stated by a single claim:

  | FN rate | 1 link (n = 51) | 2 links (n = 22) | 3+ links (n = 40) |
  |---|---|---|---|
  | 10% | 0.100 | 0.011 | 0.0004 |
  | 30% | 0.302 | 0.091 | 0.015 |
  | 50% | 0.499 | 0.248 | 0.091 |

  This is consistent with a pᵏ-style protection effect, as expected from our independent sampling. Almost all exposure
  comes from single-link facts.
* **Representation redundancy.** When the same stale fact appears in several separate claims, any surviving copy leaks
  it. For the 7 repeated stale facts, exposure is 0.051 at 10%, 0.218 at 30% and 0.457 at 50%. That is consistent with an
  any-copy-survives effect similar to 1 − (1 − p)ᵏ. With only seven facts, we treat this as indicative.

**Answer to RQ4.** Within the tested range, fine provenance keeps its utility advantage under heavy plausible over-linking
and degrades more gracefully than equally imperfect coarse provenance. Matching ideal coarse security, however, requires
high dependency recall. Missing and spurious dependencies fail asymmetrically.

---

## 9. Discussion

**Lesson 1: Memory-unit size and provenance-target granularity are separate choices.** Splitting memory into smaller
pieces does not localize revocation if every piece still points to a coarse source (§7). Localization comes from what the
provenance points to.

**Lesson 2: Coarse provenance reduces bookkeeping but enlarges fault domains.** One session link per note is cheap. But
one lost link can release a whole note's stale content (up to 7 stale facts here), and Phase 7 shows that such releases
change answers.

**Lesson 3: Fine provenance improves precision but needs high recall.** Claim-level fact provenance reduces collateral
about 16× and preserves downstream answers. Its security, though, depends on recording the true dependencies: roughly 96%
recall is needed to stay within our tolerance of ideal coarse provenance.

**Lesson 4: Under-linking and over-linking have asymmetric costs.** In our controlled noise model, provenance extraction
should prioritize recall over precision. This does not make arbitrary over-linking harmless. Our spurious candidates are
plausible same-episode facts, only some of which later change. A deployment where many candidate sources are frequently
revoked could see a larger false-positive cost.

**Lesson 5: Redundancy is neither universally good nor bad.** Our results involve three distinct forms:
1. *Dependency redundancy:* several true provenance dependencies protect one claim. A missed edge can be compensated by
   another blocking dependency (§8). The same mechanism protects multiply-linked coarse units under random link loss (§7).
2. *Representation redundancy:* the same stale fact appears in several memory claims, so any surviving copy can expose it
   (§8). Duplicating revocable content across artifacts increases exposure.
3. *Memory-channel redundancy:* the same valid fact exists both in generated memory and in a structured store. This masks
   the downstream utility loss caused by revoking generated memory (§6.2).

**Lesson 6: Evaluate both what survives and what disappears.** A system can achieve perfect "forgetting" by deleting too
much. Revocation should be evaluated on residual stale information *and* on collateral loss of valid information. Utility
should be measured where valid information has no redundant copy, or the cost of over-revocation may go unseen.

**Why this paper characterizes rather than recovers provenance.** We first built a hidden-dependency recovery method. It
reached 0.95 recall at 1/20 false blocking, but it selected exactly the same notes as the trivial check "does the note
contain the invalidated old value?" (Appendix D). MEME-derived notes copy values nearly verbatim, so they cannot
discriminate semantic recovery methods. We therefore shifted to characterizing how provenance representation shapes
revocation. The noise analysis (§8) quantifies what any recovery or extraction method would need to achieve.

**Application scenarios.**
* *Coding agents:* in the Jest/pnpm/OAuth/port example, file- or session-level provenance forces a choice between stale
  advice and lost valid facts. Claim-level provenance revokes only the test-framework claim, provided its dependency is
  recorded.
* *Enterprise assistants:* summaries that mix several documents face the same choice when one document changes or access
  is withdrawn.

These are motivations, not evaluated systems.

---

## 10. Limitations

* **Scale and models.**
  * The generated-memory study uses 20 MEME episodes, and one writer model (Codex) produced all persistent notes.
  * Behaviour was measured with Codex (Phase 7) and two local open models. Family and size are confounded, and the Codex
    model identity is not exposed.
* **Scoring.** Deterministic string matching. Paraphrases may be missed. No LLM judge, so these are not official MEME
  results.
* **Idealized provenance.** The initial claim → fact edge set comes from controlled value matching against the store, not
  from a learned production provenance extractor. The structured store's own lineage is always complete.
* **Synthetic provenance noise.**
  * Link omissions are independent.
  * False-positive candidates are restricted to same-episode facts, and only about 36% of them are later invalidated, so
    the observed false-positive robustness may not generalize to settings with frequent source revocation.
  * The noise results are state-level. No behavioural model calls were run under noise.
  * Only seven stale facts are repeated across claims.
* **Behavioural design.**
  * The notes-only arm is secondary. It was motivated by the absence of unique-to-note facts in the primary arm and was
    pre-registered before inference.
  * Utility questions are template-generated (9 of 24 ask for a quoted life philosophy).
* **Change handling.** The note writer never sees the change session. Revocation is performed by the lineage gate, not by
  the agent editing its own memory.
* **No production system** was evaluated.

---

## 11. Conclusion

In a controlled evolving-memory setting, revocation in persistent LLM memory depends on two separate decisions: how much
information each memory unit consolidates, and what its provenance points to.
* Coarse provenance suppresses stale information but creates large collateral loss and large failure domains. When the
  revoked memory is the only copy, the agent loses answers it should still give.
* Fine claim-level fact provenance sharply improves revocation precision and downstream utility. It is not automatically
  safe, though: its security depends on recording true dependencies with high recall, while plausible spurious links
  cost comparatively little.
* Redundancy cuts both ways. True dependency redundancy protects, duplicated stale content exposes, and redundant valid
  memory hides utility loss.

Designing revocable memory therefore means balancing revocation precision, provenance recall, metadata cost, failure
locality and redundancy, and evaluating both the stale information that survives and the valid information that
disappears.

---

## Appendix A. Additional figures

| Figure | File | Content |
|---|---|---|
| A1 | `figures/figA1_controlled_lineage.png` | Controlled lineage completeness vs recall, Cascade and Absence |
| A2 | `figures/figA2_behavioral_utility.png` | Utility accuracy by representation, both arms |
| A3 | `figures/figA3_part1_tradeoff.png` | Part 1 security–utility scatter |
| A4 | `figures/figA4_single_link_severity.png` | Stale facts exposed by one lost link, by consolidation level |
| A5 | `figures/figA5_random_link_loss.png` | Expected exposure under random runtime link loss |
| A6, A7 | `figures/figA6_noise_grid_residual_stale.png`, `figA7_noise_grid_collateral.png` | FN × FP grid: raw residual stale and collateral heatmaps |
| A8 | `figures/figA8_noise_dominance_map.png` | Pre-registered dominance map against perfect coarse provenance (secondary, threshold-based) |

## Appendix B. Part 1 single-link failure analysis

| Representation | Share of guarding links whose loss exposes stale facts | Stale exposed per lost guarding link (mean / max) |
|---|---|---|
| Whole note, 1 session link | 100% | 2.1 / 7 |
| Whole note, entity links | 31% | 0.32 / 2 |
| Per claim | 43% | 0.43 / 1 |
| Per fact (oracle) | 100% | 1.0 / 1 |

## Appendix C. Provenance-noise details

* FP secondary per-link model: collateral 0.219 at 50%.
* Leave-one-episode-out moves all means by ≤ 0.02, with no change in ordering.
* The redundancy analysis was corrected after the first run, from links summed across claims to links within one claim.
  This was disclosed, and no sampling or metric changed.
* Full tables: `results/provenance_noise/curves.md`, `grid.md`.

## Appendix D. Hidden-dependency recovery vs lexical baseline

| Method (all 80 notes; threshold pre-registered on a dev split) | Recall | Precision | Benign notes wrongly blocked |
|---|---|---|---|
| Combined recovery score (τ = 0.65) | 0.950 | 0.983 | 1/20 |
| Lexical: note contains an invalidated old value | 0.950 | 0.983 | 1/20 |
| Session re-matching only (post hoc) | 1.000 | 0.968 | 2/20 |
| Dependency language only | 0.367 | 1.000 | 0/20 |
| Embedding similarity only | 1.000 | 0.750 | 20/20 |

## Appendix E. Artifact map

| Result | Design commit | Frozen results | Files |
|---|---|---|---|
| Controlled lineage | – | `479cc35` | `results/lineage_ablation/` |
| Transformation boundary (Phase 7) | `0364bc7` | `7debcfc` | `results/phase7_provenance_granularity/` |
| Blast radius, Part 1 | `f22a88f` | `d73980b` | `results/revocation_blast_radius/part1_*` |
| Granularity, Part 2 | `c80a801` | `9145c84` | `results/revocation_blast_radius/part2_*` |
| Behavioural validation | `6656e38` | `82ea456` | `results/revocation_behavioral_validation/` |
| Provenance noise | `f599e29` | `6ece2d2` | `results/provenance_noise/` |

## Appendix F. Literature verification still required

The following must be checked against full texts before any novelty claim:
* that prior revocation and repair systems assume recorded lineage;
* whether any prior work separates memory-unit from provenance-target granularity;
* overlap with over-deletion analyses;
* analogues of the redundancy and recall-vs-precision tradeoffs in database, workflow-provenance and fault-tolerance
  literature;
* AMU paper details (only code and results were reproduced);
* venues for MEME and MINJA.

"Compaction Laundering" could not be located and is not cited.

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
