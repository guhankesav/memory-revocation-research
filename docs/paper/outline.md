# Paper outline (internal planning document; revised after the provenance-noise experiment)

Source of truth: frozen results at `d73980b` (Part 1), `9145c84` (Part 2), `82ea456` (Part 3), `6ece2d2` (provenance
noise), plus Phases 5 and 7 and the IDR experiment.

## Title

**What Should Memory Remember It Came From? Provenance Granularity and the Cost of Revocation in Persistent LLM Memory**

## Thesis

Revocation in persistent LLM memory depends on two separate decisions:
* how much information is consolidated into each memory unit;
* what semantic object the provenance points to.

Coarse provenance suppresses stale information but creates large collateral loss and large failure domains. Fine
claim-level fact provenance sharply improves precision and downstream utility, but it is not automatically safe: its
security depends on recording true dependencies with high recall.

The design problem spans revocation precision, provenance recall, metadata cost, dependency redundancy, failure locality
and memory redundancy. It is not "finer is better".

## Research questions (final)

* **RQ1.** What happens when provenance is incomplete? (Phase 5 controlled lineage; Phase 7 transformation boundary)
* **RQ2.** What does conservative revocation cost? (Part 1 blast radius; Part 3 behavioural validation)
* **RQ3.** How do memory-unit granularity and provenance-target granularity interact? (Part 2: consolidation, metadata,
  single-link failures, random link loss)
* **RQ4.** How robust are fine-grained provenance benefits to imperfect provenance? (provenance-noise experiment)

## Contributions (final, five)

1. A controlled evolving-memory harness that separates structured maintenance, generated notes and provenance
   representation.
2. Incomplete transformation-boundary provenance produces silent stale state and stale answers across three backends.
3. Revocation blast radius: 65.5% collateral for whole-note revocation vs 4.0% for claim-level fact provenance, with
   unchanged stale suppression. Behavioural loss appears when generated memory is the only copy, and memory redundancy
   masks it.
4. Memory-unit and provenance-target granularity are distinct. Smaller units alone do not help; fact targets do. Metadata
   and failure-locality tradeoffs are characterized.
5. An asymmetric error profile under imperfect provenance:
   * about 96% link recall is needed to stay within the pre-registered tolerance of ideal coarse provenance;
   * the utility advantage survives through 50% plausible spurious links;
   * dependency redundancy protects, duplicated stale content exposes.

## Main figures (final)

| # | Content | File |
|---|---|---|
| 1 | Architecture + mixed-memory example | `figures/fig1_architecture.png` |
| 2 | Phase 7 stale answers under transformation-link loss, 3 models | `figures/fig2_transformation_link_loss.png` |
| 3 | Metadata vs collateral, session vs fact schemes, G1–G5 | `figures/fig3_metadata_vs_collateral.png` |
| 4 | Behavioural security + utility (combined success), whole-note vs per-claim vs no provenance | `figures/fig4_behavioral_combined.png` |
| 5 | Provenance noise: FN security curve + FP collateral curve (two panels) | `figures/fig5_provenance_noise.png` |
| A1–A8 | Controlled lineage; utility accuracy; Part 1 scatter; single-link severity; random link loss; noise grid heatmaps; dominance map | `figures/figA*` |

## Results flow

1. Incomplete provenance causes silent stale state (§5.1).
2. A missing transformation-boundary link changes answers (§5.2).
3. Whole-note revocation fixes stale state but creates collateral (§6.1).
4. Collateral becomes utility failure when no redundant copy exists (§6.2).
5. Smaller memories do not help unless provenance is semantically finer (§7).
6. Granularity brings metadata and robustness tradeoffs (§7).
7. Fine provenance stays useful under imperfect annotation, but strong security needs high recall (§8).

## Claims still requiring full-text literature verification

* That prior revocation and repair systems assume recorded lineage (AfterDeleteBench, MemoRepair, Execution-State
  Unlearning, Agentic Unlearning, MemLineage).
* Whether prior work separates memory-unit from provenance-target granularity, including the database and workflow
  provenance literature.
* Overlap with over-deletion analyses ("Can Agents Forget When Asked?").
* Analogues of the redundancy and recall-vs-precision tradeoffs in the provenance and fault-tolerance literature.
* AMU paper details (only code and results were reproduced).
* MEME and MINJA venues.
* The 2009 provenance-reconstruction citation.
* "Compaction Laundering" was not found and must not be cited.
