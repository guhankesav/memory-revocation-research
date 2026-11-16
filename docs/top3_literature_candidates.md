# Slide 3: candidate papers (Guhan picks the final three)

The repository does **not** record which three papers Guhan considers most influential. The literature notes
(`docs/literature_check_2026-11.md`) rate overlap with our method. That is not the same as Guhan's own judgement of
impact. Professor Kingsley asked that the selection not be made by an AI assistant, so this file only lists candidates
and the case for each. Guhan picks the final three, and Slide 3 of the weekly deck has three labelled slots (Paper A,
Paper B, Paper C) waiting for that choice.

All candidates are arXiv-verified except AMU (IEEE Access; title and DOI confirmed, PDF not yet read). Most were
checked at abstract level only.

### 1. Lineage-Aware Memory Governance / AMU (Sangaraju & Vissa, IEEE Access 2026)
The project started from this paper. Phase 1 reproduced the authors' experiments, and Phases 3–5 adapted its central
idea (gate what derived information can be used by looking at recorded lineage) to MEME facts. It is the clearest
statement of "lineage-based control". Its own degradation experiment shows the guarantee weakening as lineage becomes
incomplete. That is the assumption our work stresses: the gate is only as good as the recorded lineage. Caveat: it is
an authorization system over database columns, not a revocation system, and we have not read the paper PDF, only the
code and results.

### 2. AfterDeleteBench (Saleh et al., arXiv 2610.31366)
The strongest outside statement of our gap. It retires derived memories by closure over **recorded** provenance and
treats that as an idealized upper bound. It also names incomplete provenance and compressed summaries as open problems.
If the slide's second bullet is "deletion and repair of derived state", this paper connects most directly to what we
measure. Caveat: we have only read the abstract; the full text needs a careful read before we position against it.

### 3. Execution-State Unlearning / "Forgetting Without Restarting" (Yao et al., arXiv 2609.04875)
Of the candidates, this one deals most directly with deleted information surviving inside summaries and other derived
agent state. It repairs that state by provenance-guided selective replay. That makes it a good example of "repair works
when the provenance log exists": it relies on logged source-ID propagation, which is exactly what we remove. Could
replace or pair with AfterDeleteBench in the deletion/repair slot.

### 4. MemoRepair (Zhao et al., arXiv 2605.07242)
Cascade repair of dependent memories, close to MEME's Cascade task. Its guarantee assumes complete influence provenance.
A good choice if the slide should emphasize "dependents must be repaired, not only the source". It is very close to
AfterDeleteBench and Execution-State Unlearning in what it assumes, so picking more than one of the three may be redundant.

### 5. Memory Provenance Laundering in LLM Agents (Xu et al., arXiv 2607.29167)
The paper that names our failure mode: LLM consolidation keeps the content but drops the source and trust signals. A
natural fit for the third slot ("transformation can lose provenance"). Its defence still assumes the platform keeps
provenance, which leaves recovery open.

### 6. MEME (Jung et al., arXiv 2605.12477)
Not a "how others studied revocation" paper. It is the benchmark that makes evolving-memory dependencies measurable,
with Cascade, Absence and Deletion tasks. It reports that current memory systems do poorly on Cascade and Absence.
Probably better in the speaker notes or Slide 5 (our setup) than in Slide 3, but it is a fair choice if Guhan wants one
slot for "how the problem is measured".

### Not candidates for Slide 3, but useful in the notes
* AgentPoison and MINJA: they show persistent agent memory is security-sensitive (attack side).
* MemLeak: deleted facts resurface through correlated retained content. An alternative for the transformation slot.
* "Compaction Laundering": named in the brief but **not found** in the repo or in searches. A citation is needed.
