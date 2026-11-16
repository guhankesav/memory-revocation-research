# Literature check before any novelty claim (2026-11-16)

Method: web search via a delegated research agent. Every item is marked **V** (title and arXiv ID confirmed),
**P** (partially confirmed: authors or venue not confirmed) or **NV** (not verified). Most items were checked at
abstract level only. Before citing anything, re-verify it.

## Named works

| Name | What it is | Overlap with hidden-dependency recovery |
|---|---|---|
| AgentPoison | Chen et al., NeurIPS 2024, arXiv:2407.12784 (V). Backdoor attack on memory/RAG. | none |
| MINJA | Dong et al., arXiv:2503.03704 (V). Memory injection using only queries. | none |
| MemSecBench | arXiv:2607.27080 (V). Write–Execute–Forget benchmark. Malicious memory persists in 84.2% of cases. | partial: evaluates repair; the abstract does not say how dependents are found |
| MemAudit | Two papers. arXiv:2605.23723 (V): post-hoc poisoning audit via replay attribution. arXiv:2606.24595 (P). | partial: attributes behaviour to memory entries, not source → derived note |
| MEME | Jung et al., arXiv:2605.12477 (V). Venue NV. | benchmark only (our dataset) |
| MemLeak | arXiv:2606.29788 (V). Deleted facts recoverable from retained correlated content. A second paper of the same name (P). | partial: measures the problem |
| MemPoison | arXiv:2607.14651 (V). arXiv:2605.29960 (P). Poisoning. | none |
| Memory Provenance Laundering | arXiv:2607.29167 (V). Consolidation drops provenance. Defence (PPMF) assumes the platform keeps provenance. | partial: names our failure mode, does not recover provenance |
| Lineage-Aware Memory Governance (AMU) | Sangaraju & Vissa, IEEE Access 2026 (P). Derivation-gated read-time access control. | partial: lineage is recorded, not recovered |
| Execution-State Unlearning | arXiv:2609.04875 (V). Provenance-guided selective replay over summaries, plans and KV cache. Uses **logged** "oracle source-ID propagation". | close in goal, different mechanism: needs a complete log |
| AkasicMEM | NV: not found. The nearest name is an unrelated LLM serving paper. | – |
| Audience Bound Persistent Memory | Exact name NV. Probably arXiv:2608.17148 "Authorization Before Context" (P). | none to partial |
| Selection Integrity for LLM Graph Memory | arXiv:2606.12290 (V). AuthSelect. | none |

## Closest overlapping systems

1. **AfterDeleteBench**, arXiv:2610.31366 (V). Retires derived memories by closure over *recorded* provenance and
   calls this an idealized upper bound. Lists incomplete provenance and compressed summaries as **open problems**.
   This is the strongest outside statement of our gap.
2. **MemoRepair**, arXiv:2605.07242 (V). Barrier-first cascade repair. Its guarantee assumes complete influence provenance.
3. **Execution-State Unlearning**, arXiv:2609.04875 (V). Uses a logged provenance graph.
4. **Agentic Unlearning**, arXiv:2602.17692 (V). Dependency closure; how the graph is built is not stated in the abstract.
5. **MemLineage**, arXiv:2605.14421 (V). Records a derivation DAG at write time, for poisoning defence.
6. **"Can Agents Forget When Asked?"**, arXiv:2610.18052 (V). Unlearning benchmark that names over-deletion as a failure mode.

Methodological precedent outside agents (all P): provenance reconstruction from document text similarity and timestamps
(Deolalikar et al., TaPP'09); news source tracing by semantic similarity (De Nies et al.); the 2014 Provenance
Reconstruction Challenge. Knowledge-editing ripple effects (MQuAKE, arXiv:2305.14795, V; RippleEdits, P) concern model
parameters, not stored notes.

## Verdict (provisional)

* **Not novel:** content-based provenance *reconstruction* as an idea. It has 2009–2015 precedent for documents.
* **Not novel:** cascading revocation through *recorded* lineage. Several 2026 systems do this.
* **Apparently open** (from abstracts): post-hoc recovery of *unrecorded* dependencies between a changed or revoked
  source and LLM-generated memory notes, evaluated by whether it restores revocation behaviour. AfterDeleteBench and
  the provenance-laundering paper name it as open.
* Any claim must cite the provenance-reconstruction precedent and position the method as an application to agent memory
  plus a behavioural evaluation. Full texts of AfterDeleteBench, MemoRepair and Execution-State Unlearning must be
  read before claiming "first".
