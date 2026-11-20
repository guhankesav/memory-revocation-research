# Paper outline (internal planning document)

Source of truth: frozen results at `d73980b` (Part 1), `9145c84` (Part 2), `82ea456` (Part 3), plus Phases 5, 7 and IDR.

## 1. Proposed title

**What Should Memory Remember It Came From? Provenance Granularity and the Cost of Revocation in Persistent LLM Memory**

Alternative (more neutral): *Revocation Blast Radius: How Memory and Provenance Granularity Shape Stale-Memory Removal in LLM Agents*

## 2. Thesis (one paragraph)

Persistent LLM agents keep memories that summarize several source facts at once. When a source changes or is revoked,
the agent has to remove the stale contribution without forgetting everything else. In a controlled evolving-memory
setting built on MEME, we find that revocation behaviour depends jointly on two separate design choices:
* how much information is consolidated into one memory unit;
* what the provenance links point to.

Incomplete provenance lets stale state survive silently. A single lost transformation-boundary link (note → source
session) is enough to bring stale answers back on three models. Conservative whole-memory revocation removes stale
facts but hides about two thirds of still-valid co-located facts. Linking memories to the facts they state cuts that
collateral roughly sixteenfold at equal security, while making units smaller without finer provenance does not help.
Finer provenance shrinks fault domains, but it is not uniformly more robust: multiply-linked coarse units can be
protected by redundancy under random link loss. Downstream, whole-memory revocation destroys answers about valid facts
when the memory is their only copy, and redundant memory channels can hide this cost in evaluation.

Provenance design is therefore a tradeoff among revocation precision, metadata cost, failure locality, redundancy and
utility. It is not a single "finer is better" rule.

## 3. Research questions

* **RQ1 (incomplete provenance).** When dependency lineage or transformation-boundary provenance is incomplete, does
  stale information survive, and does it change model answers?
* **RQ2 (cost of conservative revocation).** When one generated memory mixes stale and still-valid facts, how much valid
  information does whole-memory revocation remove, and how much does fact-level provenance recover?
* **RQ3 (two granularities; central).** How do memory-unit granularity and provenance-target granularity jointly affect:
  * collateral loss;
  * metadata cost;
  * single-link failure severity;
  * robustness to random link loss?
* **RQ4 (behaviour).** Does state-level collateral loss become downstream utility loss, without weakening stale-information
  suppression?

## 4. Contributions

1. A controlled memory-lifecycle harness on MEME. It separates the structured fact store, LLM-written memory notes, and
   provenance representations (entity, session, two-level, claim and fact), with deterministic, pre-registered evaluation.
2. Evidence that incomplete provenance causes silent stale state. Precision stays at 1.0 while recall collapses.
   Losing one transformation-boundary link is sufficient to produce stale answers on three model backends, whereas
   losing one fine-grained entity link is not.
3. A quantification of revocation blast radius:
   * whole-note revocation hides 65.5% of valid co-located facts, about 0.95 valid facts per stale fact removed;
   * fact-level provenance reduces this to 4.0% at an equal residual stale rate, for about 3.7× the provenance links.
4. Evidence that granularity is two-dimensional:
   * smaller memory units do not reduce collateral when provenance points at sessions;
   * with fact-level targets, collateral rises monotonically with consolidation;
   * coarse session links create larger, burstier fault domains;
   * yet under random independent link loss, redundancy can make multiply-linked coarse units more robust than fine ones
     within a scheme.
5. Behavioural validation on two local models:
   * equal stale suppression for whole-note and claim-level revocation;
   * a 75–88 point utility gap when notes are the only memory, which shrinks to 4–8 points when a structured copy exists.

   This shows that memory redundancy can mask revocation-induced utility loss in benchmarks.

## 5. Figure and table plan

| # | Content | File | Section |
|---|---|---|---|
| Fig. 1 | System architecture (harness) + motivating example in caption | `figures/fig1_architecture.png` | §5 |
| Fig. 2 | Phase 7 Absence stale-answer rate by provenance condition × backend | `figures/fig2_transformation_link_loss.png` | §6.2 |
| Fig. 3 | Metadata (links, bytes) vs collateral, session vs fact schemes, G1–G5 (point size = single-link exposure) | `figures/fig3_metadata_vs_collateral.png` | §8 |
| Fig. 4 | (a) single-link failure severity by level; (b) expected exposure under random link loss | `figures/fig4a_*`, `fig4b_*` | §8 |
| Fig. 5 | Behavioural combined success (security AND utility) by representation, both arms, both models | `figures/fig5_behavioral_combined.png` | §9 |
| Table 1 | Controlled lineage: completeness vs recall / Cascade / Absence | — | §6.1 |
| Table 2 | Phase 7 cross-backend stale answers | — | §6.2 |
| Table 3 | Part 1 granularity comparison (RSR, preservation, collateral, links, bytes) | — | §7 |
| Table 4 | Part 2 consolidation × scheme (collateral, links, bytes, single-link exposure, random loss at 10%) | — | §8 |
| Table 5 | Part 3 security / utility / combined + paired deltas | — | §9 |
| Appendix | A1 controlled lineage curve; A2 utility accuracy; A3 Part 1 tradeoff scatter; IDR vs lexical baseline table; dataset quirks | `figures/figA*` | App. |

## 6. Section outline

1. **Abstract.**
2. **Introduction.**
   * Coding-agent memory example (Jest → Vitest), then the enterprise example.
   * The dilemma: keep (stale survives) vs revoke (valid facts die).
   * The two granularities.
   * RQs, findings and contributions.
3. **Background and related work.**
   * Agent long-term memory and consolidation.
   * Memory as an attack surface: AgentPoison, MINJA, MemPoison, MemSecBench.
   * Evolving-memory benchmarks: MEME.
   * Lineage-based control: AMU, MemLineage.
   * Deletion and repair of derived state: AfterDeleteBench, MemoRepair, Execution-State Unlearning, Agentic Unlearning,
     "Can Agents Forget".
   * Provenance loss in consolidation: Memory Provenance Laundering, MemLeak.
   * Classic provenance reconstruction.
   * Positioning: prior systems assume recorded lineage; we characterize what the representation of lineage costs.
4. **Problem definition.**
   * Source fact, memory artifact, claim, provenance relation, revocation event.
   * Stale vs valid co-located information.
   * Memory-unit granularity (u) vs provenance-target granularity (t).
   * The revocation rule.
   * Metrics: residual stale rate, collateral loss, valid lost per stale removed, metadata, single-link exposure,
     expected exposure under random loss.
5. **Experimental setup.**
   * MEME nofiller.
   * Controlled fact store.
   * Codex notes.
   * Answer backends.
   * Harness (JSON/JSONL, caching, deterministic scoring, pre-registration).
   * "A controlled lifecycle replay, not a production assistant."
6. **RQ1: incomplete provenance.** §6.1 controlled lineage (Table 1); §6.2 transformation boundary (Fig. 2, Table 2).
7. **RQ2: the cost of conservative revocation** (Table 3).
8. **RQ3: memory-unit vs provenance-target granularity** (central).
   * Collateral (Fig. 3, Table 4).
   * Metadata.
   * Single-link fault domains (Fig. 4a).
   * Random link loss and redundancy (Fig. 4b).
9. **RQ4: downstream behaviour** (Fig. 5, Table 5). Includes redundancy masking and the substitution observation.
10. **Discussion.**
    * Precision vs metadata.
    * Fault-domain size vs redundancy.
    * Evaluation pitfall: redundancy masking.
    * Why the paper moved from recovery to characterization (IDR = lexical baseline).
    * Design implications for coding and enterprise agents.
11. **Limitations.**
12. **Conclusion.**
13. **Appendix.**

Consistency checks done:
* RQ1 covers Results 1–2.
* RQ2 covers Result 3.
* RQ3 covers Results 4–6.
* RQ4 covers Result 7.
* IDR sits in the Discussion and Appendix as a secondary result.

## 7. Claims that still need literature verification (full texts)

* "Prior revocation and repair systems assume recorded lineage." Checked from abstracts only for AfterDeleteBench,
  MemoRepair, Execution-State Unlearning, Agentic Unlearning and MemLineage.
* "No prior work separates memory-unit granularity from provenance-target granularity for revocation." Unverified;
  needs a full-text search, including database provenance-granularity work (fine- vs coarse-grained lineage, e.g.
  workflow provenance).
* "No prior work measures collateral loss (over-revocation) of co-located valid memory." "Can Agents Forget When Asked?"
  names over-deletion. The overlap must be checked.
* "The redundancy-vs-locality tradeoff under random link loss has not been reported for agent memory." Classic fault
  tolerance and database lineage literature likely have analogues; cite them rather than claim novelty.
* AMU details: the paper PDF has not been read. Only the code and the committed results were reproduced.
* MEME venue (ICML vs NeurIPS 2026) is unverified. MINJA venue is from the literature agent and is only partly verified.
* Classic provenance reconstruction citations (Deolalikar et al. TaPP'09; De Nies et al.; 2014 challenge) are only
  partly verified.
* "Compaction Laundering" was not found and must not be cited.
