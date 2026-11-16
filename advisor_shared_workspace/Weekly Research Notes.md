# Independent Study  
LLM Agent Memory Security and Revocation  
Weekly Meeting Notes

_How to use: copy the empty template at the bottom for each new meeting and put the newest entry at the top. Keep it short and honest. Write down numbers you will need later, and say where they came from._

---

## Entry: Meeting 1

### Date

2026-11-__ (fill in on the day)

### Meeting number

1

### Research question this week

How can an LLM agent safely revoke information when its LLM-generated memories have incomplete provenance?
This week's narrower question: is ONE missing provenance link between a generated note and the session it came from enough to make stale information come back in answers? And if so, can we recover the missing link from the note text?

### What I completed since the last meeting

- Phase 7: provenance granularity experiment (entity-level vs session-level vs two-level provenance), same 20 MEME episodes and the same 80 Codex-written notes as Phase 6. Design written and committed before running.
- Ran it with three answer models: Codex (reused cached Phase 6 answers, 0 new calls), Qwen 2.5 7B and Llama 3.2 3B (both local via Ollama, new runs).
- Part 2: built a first ImplicitDependencyRecovery baseline (note mentions old value, dependency wording, re-matching the note to its source session, embedding similarity). Design committed before running.
- Literature check on revocation / provenance / memory-security papers (abstract level). Wrote up a project overview with an architecture diagram.
- Set up this shared workspace: notes doc, papers folder, weekly slide template.

### Main results

- Losing ONE note→session provenance link raised stale Absence answers by +15 pts (Codex), +28 pts (Qwen) and +26 pts (Llama). All 95% CIs exclude 0.
- If the lost link belongs to the note that actually holds the stale value: stale Absence rate 0.46 (Codex), 0.85 (Qwen), 0.81 (Llama).
- Losing one entity-level link did nothing (0 on all three). Notes usually have several changed parents, so the remaining links still block the note.
- Recovery: found 57 of 60 hidden dependencies (recall 0.95). Wrongly blocked 1 of 20 unrelated notes. Stale Absence answers went to 0 for all three models.
- Decision gate for Part 1 was GO (pre-registered criterion met by Codex and by both open models).

### Problems or unexpected findings

- The recovery method flagged exactly the same notes as a trivial check: does the note literally contain the old value? So the method does NOT beat the lexical baseline. MEME notes copy values almost word for word, which makes recovery too easy to test anything semantic.
- Qwen and Llama leak deleted values far more than Codex (70% vs 5% of Deletion tasks with no provenance). So "Absence is the uniquely vulnerable task" only holds for Codex.
- Codex ignores a stale note more often when lots of notes are visible (0.19 stale with no provenance vs 0.46 when only the stale note survives). I don't know why yet.
- The Codex result is not blind: Phase 6 had already produced those answers. Qwen/Llama are the blind replication.
- "Compaction Laundering" was on my paper list but I can't find a paper with that name. I need the citation.
- Official MEME run (OpenAI API + GPT-4o judge) is still blocked: no OPENAI_API_KEY.

### Decisions made during meeting

- (fill in during the meeting)

### Questions for Sara

- Does this narrower gap make sense: recovering missing provenance from semantically transformed persistent memories, after the literal source evidence has disappeared?
- For Phase 8, how should I make the transformed memories realistic (model-written in different styles vs hand-designed paraphrase / abstraction / merge)?
- Is it worth getting API access for the official MEME setup now, or keep using exploratory backends until the method is clearer?
- Which 3 papers should anchor the related-work slide? (I'll propose my picks; candidates are in docs/top3_literature_candidates.md.)

### Tasks for next week

- Write and commit the Phase 8 design: semantic hidden-lineage evaluation (paraphrase, abstraction, inference, multi-source merge, multi-hop).
- Baselines first: exact value match, lexical match, BM25, embeddings, source-session re-matching.
- Pick my top 3 papers for Slide 3. Read AfterDeleteBench, MemoRepair and Execution-State Unlearning in full.
- Get the AMU paper PDF manually (IEEE blocked automated download) and find the Compaction Laundering citation.
- Optional: run the prepared arm where Qwen writes its own notes, to measure note capture for an open model.

### Papers discussed

- Lineage-Aware Memory Governance / AMU (IEEE Access 2026): what we reproduced in Phase 1.
- MEME (arXiv 2605.12477): our dataset.
- AfterDeleteBench, MemoRepair, Execution-State Unlearning: closest work. They assume recorded provenance.
- Memory Provenance Laundering, MemLeak: transformation loses or leaks provenance.
- AgentPoison, MINJA: background on memory as an attack surface.
- Full list with PDFs: Papers/README.md

### Changes to research direction

- Moving from "is incomplete lineage a problem?" (yes: Phases 5–7) to "can missing provenance be recovered once the literal evidence is gone?"
- MEME as-is is too lexically easy for the recovery question. Phase 8 needs derived memories without the lexical shortcut.

### Important numbers / experiments to remember

- MEME nofiller: 100 episodes (50 personal life, 50 software project). Controlled store: 2,334 fact records, 344 dependency edges, 1,664 edge-removal masks.
- Phase 5 (controlled, no LLM): about 79% lineage completeness gives recall 0.707. 339/344 single-edge removals break at least one clean task. Precision stays 1.0 (silent under-revocation).
- Phase 6 (Codex notes, 20 episodes, 80 notes): notes contain the later-stale value 97% (Cascade), 96% (Absence), 85% (Deletion). No provenance: Absence correct 0.79, stale 0.19.
- Phase 7: one lost note→session link gives +0.154 [0.08, 0.23] Codex, +0.279 [0.22, 0.32] Qwen, +0.263 [0.20, 0.31] Llama (clean Absence, n = 26).
- Part 2: recall 0.95, precision 0.98, false blocking 1/20. Identical to the lexical baseline. Session re-matching alone (post hoc): recall 1.00, false blocking 2/20.
- All model results are exploratory (EXPLORATORY_CODEX_BACKEND / local open models), with deterministic scoring. Not official MEME results.
- Source of truth: repo commit 7debcfc; results/phase7_provenance_granularity/, results/implicit_dependency_recovery/.

---

## Template (copy for each new meeting)

### Date

- 

### Meeting number

- 

### Research question this week

- 

### What I completed since the last meeting

- 

### Main results

- 

### Problems or unexpected findings

- 

### Decisions made during meeting

- 

### Questions for Sara

- 

### Tasks for next week

- 

### Papers discussed

- 

### Changes to research direction

- 

### Important numbers / experiments to remember

- 

