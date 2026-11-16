# Papers manifest

These are the papers that the project's literature notes (`docs/literature_check_2026-11.md`) and earlier phase docs
actually discuss. I did not add papers from anywhere else.

**How the details were checked.** On 2026-11-16 I checked every arXiv entry's title and first authors against its
arxiv.org abstract page. All PDFs come from arxiv.org. Venues are listed only when the project notes recorded them;
otherwise "arXiv" plus the year and month taken from the ID.

**A caution on the "contributes" and "differs" columns.** Most papers were checked at abstract level. The notes say
which ones still need a full-text read: AfterDeleteBench, MemoRepair and Execution-State Unlearning.

## Core: directly about agent-memory revocation, provenance or our benchmark

| Paper | Authors | Venue / Year | Why I read it | What it contributes to my problem | How it differs from what we study | PDF filename | PDF source URL |
|---|---|---|---|---|---|---|---|
| Lineage-Aware Memory Governance: A Derivation-Gated Framework for Privacy-Preserving Column-Level Access Control in Enterprise AI Agents (AMU) | Sangaraju & Vissa | IEEE Access, 2026 (DOI 10.1109/ACCESS.2026.3730363) | Starting point. Phase 1 reproduced the authors' code. | Gating on recorded derivation lineage; shows results degrade as lineage completeness drops | Read-time **authorization** over database columns, not revocation. Assumes lineage is recorded. | — | **PDF NOT YET DOWNLOADED.** IEEE blocked automated access in Phase 1. Download in a browser from https://doi.org/10.1109/ACCESS.2026.3730363 (IEEE Access is open access). |
| MEME: Multi-entity & Evolving Memory Evaluation | Jung, Rubinstein, Uselis, et al. | arXiv 2605.12477 (2026) | Our dataset and task definitions | Cascade / Absence / Deletion tasks with dependency metadata | A benchmark only, with no recovery method. We use its nofiller split in our own controlled adaptation. | MEME_2605.12477.pdf | https://arxiv.org/pdf/2605.12477 |
| AfterDeleteBench: Auditing Post-Deletion Information Persistence in LLM Agents | Saleh, Nahavandi, Salarian, et al. | arXiv 2610.31366 (2026) | Closest overlap found in the literature check | Retires derived memories by closure over recorded provenance; calls that an idealized upper bound | Lists incomplete provenance and compressed summaries as **open problems**, which is our gap | AfterDeleteBench_2610.31366.pdf | https://arxiv.org/pdf/2610.31366 |
| MEMOREPAIR: Barrier-First Cascade Repair in Agentic Memory | Zhao, Dai, Kou, et al. | arXiv 2605.07242 (2026) | Cascade repair of dependent memory | Withdraws and rebuilds descendants of a bad memory | Its guarantee assumes **complete** influence provenance | MemoRepair_2605.07242.pdf | https://arxiv.org/pdf/2605.07242 |
| Forgetting Without Restarting: Execution-State Unlearning for Stateful LLM Agents | Yao, Wei, Huang, et al. | arXiv 2609.04875 (2026) | Deletion reaching summaries, plans and KV cache | Provenance-guided selective replay over derived execution state | Uses a **logged** provenance graph ("oracle source-ID propagation"); does not infer missing edges | ExecutionStateUnlearning_2609.04875.pdf | https://arxiv.org/pdf/2609.04875 |
| Memory Provenance Laundering in LLM Agents: A Non-Amplification Firewall for Persistent Memory | Xu, Xiao, Shao, et al. | arXiv 2607.29167 (2026) | Names our failure mode | Shows consolidation drops source/trust signals; proposes a provenance-based firewall (PPMF) | The defence assumes the platform keeps provenance; it does not recover lost provenance | MemoryProvenanceLaundering_2607.29167.pdf | https://arxiv.org/pdf/2607.29167 |
| MemLineage: Lineage-Guided Enforcement for LLM Agent Memory | Ouyang, Hou | arXiv 2605.14421 (2026) | Lineage in agent memory | Records a derivation DAG when memory is written | Aimed at poisoning defence; lineage is recorded, not recovered | MemLineage_2605.14421.pdf | https://arxiv.org/pdf/2605.14421 |
| Agentic Unlearning: When LLM Agent Meets Machine Unlearning | Wang, Wang, Wang, et al. | arXiv 2602.17692 (2026) | Deletion across memory and parameters | "Dependency closure" for unlearning | The abstract does not say how the dependency graph is built | AgenticUnlearning_2602.17692.pdf | https://arxiv.org/pdf/2602.17692 |
| Can Agents Forget When Asked? A Benchmark for Memory Unlearning in LLM Agents | Xie, Wang, Ge, et al. | arXiv 2610.18052 (2026) | Forgetting benchmark | End-to-end forget requests rarely succeed; flags **over-deletion** as a failure mode | A benchmark with no dependency inference. Relevant to our false-blocking metric. | CanAgentsForget_2610.18052.pdf | https://arxiv.org/pdf/2610.18052 |
| MemLeak: Diagnosing Information Leaks in Multimodal Agent Memory | Wang, Zhang | arXiv 2606.29788 (2026) | Deleted info resurfacing | Deleted facts can be recovered from retained correlated content | Measures the problem; no recovery of dependencies | MemLeak_2606.29788.pdf | https://arxiv.org/pdf/2606.29788 |
| MemSecBench: Tracking Agent Memory Poisoning from Persistence to Consequence and Repair | Chen, Xie, Fu, et al. | arXiv 2607.27080 (2026) | Memory security benchmark that includes repair | Malicious memory persists; selective repair is hard | Poisoning focus; the abstract does not say how dependents are found | MemSecBench_2607.27080.pdf | https://arxiv.org/pdf/2607.27080 |
| MemAudit: Post-hoc Auditing of Poisoned Agent Memory via Causal Attribution and Structural Anomaly Detection | Tan, Yao, Jin, et al. | arXiv 2605.23723 (2026) | Post-hoc attribution of behaviour to memory | Replay-based attribution plus graph anomaly detection | Attributes behaviour to entries; does not link a source to the notes derived from it | MemAudit_PoisonAudit_2605.23723.pdf | https://arxiv.org/pdf/2605.23723 |
| MemAudit: Auditing Long-Term Agent Memory via Hidden User-State Recovery | Ma, Zhou, Huang, et al. | arXiv 2606.24595 (2026) | Second paper with the same name, found in the check | Audits long-term memory via hidden user-state recovery | Abstract-level only; relation to our problem not yet assessed | MemAudit_HiddenUserState_2606.24595.pdf | https://arxiv.org/pdf/2606.24595 |

## Security background: memory as an attack surface

| Paper | Authors | Venue / Year | Why I read it | What it contributes to my problem | How it differs from what we study | PDF filename | PDF source URL |
|---|---|---|---|---|---|---|---|
| AgentPoison: Red-teaming LLM Agents via Poisoning Memory or Knowledge Bases | Chen, Xiang, Xiao, et al. | NeurIPS 2024 (arXiv 2407.12784) | Establishes persistent memory as security-sensitive | Backdoor attack through poisoned memory/RAG records | Attack paper; no revocation or provenance | AgentPoison_2407.12784.pdf | https://arxiv.org/pdf/2407.12784 |
| Memory Injection Attacks on LLM Agents via Query-Only Interaction (MINJA) | Dong, Xu, He, et al. | arXiv 2503.03704 (NeurIPS 2025 per the literature check) | Memory injection through normal use | An attacker can plant memory records using only queries | Attack paper; no revocation | MINJA_2503.03704.pdf | https://arxiv.org/pdf/2503.03704 |
| MemPoison: Uncovering Persistent Memory Threats and Structural Blind Spots in LLM Agents | Gao, Xia, Zhang, et al. | arXiv 2607.14651 (2026) | Poisoning benchmark | Persistence of poisoned memory | Poisoning, not revocation | MemPoison_Benchmark_2607.14651.pdf | https://arxiv.org/pdf/2607.14651 |
| MemPoison: Bypassing Selective Memory Mechanisms to Plant Backdoors in LLM Agents | Wang, Yang, Chen, et al. | arXiv 2605.29960 (2026) | Second paper with the same name | Backdoors that survive selective memory | Attack paper | MemPoison_Backdoor_2605.29960.pdf | https://arxiv.org/pdf/2605.29960 |
| Authorization Before Context: A Model-Neutral Audience Boundary Against Cross-Audience Memory Leakage in Agentic Systems | Liu | arXiv 2608.17148 (2026) | Probable match for "Audience Bound Persistent Memory" (exact name not found) | Fixes each memory item's audience and re-checks it before use | Access control, not revocation of derived memory | AuthorizationBeforeContext_2608.17148.pdf | https://arxiv.org/pdf/2608.17148 |
| Selection Integrity for LLM Graph Memory: An Accumulability Criterion for Information-Flow-Blind Retrieval | Fei, Fei, Wang, et al. | arXiv 2606.12290 (2026) | Graph-memory integrity | Structure writes can change what trusted facts get selected | Retrieval integrity; unrelated to stale derived memory | SelectionIntegrityGraphMemory_2606.12290.pdf | https://arxiv.org/pdf/2606.12290 |

## Adjacent: mentioned for positioning only

| Paper | Authors | Venue / Year | Why I read it | What it contributes to my problem | How it differs from what we study | PDF filename | PDF source URL |
|---|---|---|---|---|---|---|---|
| MQuAKE: Assessing Knowledge Editing in Language Models via Multi-Hop Questions | Zhong, Wu, Manning, et al. | EMNLP 2023 (arXiv 2305.14795) | Ripple effects of a changed fact | Multi-hop consequences of an edit | Inside model parameters, not stored notes | MQuAKE_2305.14795.pdf | https://arxiv.org/pdf/2305.14795 |
| RippleEdits (Cohen et al., 2023) | Cohen et al. | 2023, venue not confirmed | Ripple effects | Same idea as MQuAKE | Model parameters | — | **PDF NOT YET DOWNLOADED** (citation only partly confirmed) |
| Provenance reconstruction from document similarity (Deolalikar et al., TaPP'09); news source tracing (De Nies et al.); 2014 Provenance Reconstruction Challenge | — | 2009–2015, details not confirmed | **The methodological precedent** for recovering provenance from content | Shows text-based provenance reconstruction is not new | Documents and news, not LLM memory notes or revocation | — | **PDF NOT YET DOWNLOADED.** The citations need to be confirmed first. |

## Listed by name but not resolved

| Name | Status |
|---|---|
| **Compaction Laundering** | **NOT FOUND.** It is not in any repository doc, and searches on 2026-11-16 (arXiv API and web) found no paper with this name. The nearest result was "The Compaction Cliff in Long-Running AI Agent Memory" (arXiv 2608.22752), which may or may not be what was meant. Not downloaded. **Guhan: please add the citation or link.** |
| AkasicMEM | **NOT FOUND** in the literature check. The nearest name is an unrelated LLM-serving paper. Not downloaded. |
