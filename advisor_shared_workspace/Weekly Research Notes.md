# Independent Study
## LLM Agent Memory Security and Revocation
## Weekly Meeting Notes

_How to use this document: copy the empty template at the end for each new meeting and put the newest meeting at the top. Keep it short and honest, and write down where every number came from._

# Meeting 1

### Date

Fill in on the day of the meeting.


### Meeting number

1


### Research question this week

When an AI assistant writes notes about a user, how can it safely update or forget those notes later, if it has lost track of where each note came from?

This week I asked a smaller version of that question. If just one note loses the link to the conversation it came from, does old information sneak back into the answers? And if it does, can we find that missing link again just by reading the note?


### How our setup works, in plain words

1. We use MEME, a public test set with 100 practice episodes. Each episode is a series of five chats between a user and an assistant, plus questions with correct answers.
2. After each of the first four chats, an AI model (Codex) writes a short memory note about that chat, the way an assistant might jot down what it learned about you.
3. Each note gets a label saying where it came from. This label is called provenance or lineage.
4. In the fifth chat, something changes. For example, the user's health condition changes, or the user asks the assistant to forget something.
5. Our code follows the links like dominoes and blocks any note whose label points to something that changed. Then we ask the AI a question, using only the notes that were not blocked, and check whether it gives the old, outdated answer.
6. To test our idea, we remove one label at a time and see what goes wrong.

### What I completed since the last meeting

1. Finished Phase 7. I compared three ways of labeling where a note came from: by each fact it mentions, by the conversation it came from, and by both together. I used the same 20 episodes and the same 80 notes as Phase 6, and I wrote down and saved the plan before running anything.
2. Tested three AI models as the question answerer: Codex, Qwen 2.5 7B, and Llama 3.2 3B. The Codex answers were reused from earlier, so no new Codex calls were needed. Qwen and Llama ran on my own laptop.
3. Built a first version of a recovery method, called ImplicitDependencyRecovery. It reads each note and guesses which notes secretly depend on a fact that changed, even when the label is missing.
4. Checked related papers (mostly their abstracts so far) to see what other researchers have already done.
5. Set up this shared folder: these notes, the papers folder, and the weekly slides.

### Main results

1. When one note lost its link to its conversation, outdated answers on Absence questions went up by 15 points for Codex, 28 points for Qwen, and 26 points for Llama. All three increases are clearly above zero.
2. When the missing link belonged to the exact note holding the old value, the outdated answer rate was 0.46 for Codex, 0.85 for Qwen, and 0.81 for Llama.
3. When a note lost one smaller link (to a single fact), nothing changed. The note still had other links that kept it blocked.
4. The recovery method found 57 of the 60 hidden links (95 percent) and wrongly blocked only 1 of 20 harmless notes. After recovery, outdated Absence answers dropped to zero for all three models.
5. The planned decision check for Part 1 passed, so moving on to Part 2 was justified.

### Problems or surprises

1. The recovery method picked exactly the same notes as a very simple check: does the note contain the old value word for word? So it does not beat the simple check yet. The notes in this dataset copy values almost exactly, which makes the test too easy.
2. Qwen and Llama repeat deleted information much more often than Codex. With no links at all, they leaked the deleted value in 70 percent of Deletion questions, compared with 5 percent for Codex. So Absence questions are not the only weak spot for the open models.
3. Codex ignores an outdated note more often when many notes are shown at once. I do not know why yet.
4. The Codex result was not a fresh test, because those answers already existed from Phase 6. Qwen and Llama were the fresh tests.
5. I could not find a paper called Compaction Laundering. I need the exact citation.
6. The official MEME setup (the OpenAI API plus their GPT 4o grader) still cannot run, because I do not have an API key.

### Decisions made during meeting

Fill in during the meeting.


### Tasks for next week

1. Write and save the plan for Phase 8: a harder test where notes reword, summarize, combine, or infer things, so the old value is no longer copied word for word.
2. Try simple methods first: exact match, word match, BM25 search, embeddings, and matching a note back to the conversation it most likely came from.
3. Choose my top three papers. Fully read AfterDeleteBench, MemoRepair, and Execution State Unlearning.
4. Download the AMU paper by hand and find the Compaction Laundering citation.
5. Optional: let Qwen write its own notes and check how often they keep values that later become outdated.
6. Optional: a small test where the AI updates its own memory after the change, to compare with our lineage gate.

### Papers discussed

1. Lineage Aware Memory Governance (AMU), IEEE Access 2026. This is the system we reproduced in Phase 1.
2. MEME. This is our dataset.
3. AfterDeleteBench, MemoRepair, and Execution State Unlearning. These are the closest work to ours, but they all assume the links are already recorded.
4. Memory Provenance Laundering and MemLeak. These show that rewriting memory can lose or leak where it came from.
5. AgentPoison and MINJA. These show that an AI agent's memory can be attacked.
6. The full list with PDFs is in Papers/README.md.

### Changes to research direction

1. Before, the question was: is missing lineage a problem? Phases 5, 6, and 7 say yes.
2. Now the question is: can we find a missing link again after the original words are gone?
3. The MEME notes are too easy for that, so Phase 8 needs notes that do not copy the old value word for word.

### Important numbers to remember

1. MEME dataset: 100 episodes (50 about personal life, 50 about software projects). Our controlled store: 2,334 facts, 344 links between facts, and 1,664 tested combinations of missing links.
2. Phase 5 (no AI involved): with about 79 percent of links kept, only about 71 percent of updates still worked. 339 of 344 single missing links broke at least one question. The system never blocked the wrong thing; it just failed to block old information.
3. Phase 6 (Codex notes, 20 episodes, 80 notes): the notes contained a value that later became outdated 97 percent of the time for Cascade, 96 percent for Absence, and 85 percent for Deletion. With no links at all, correct Absence answers dropped to 0.79 and outdated answers rose to 0.19.
4. Phase 7: one missing note to conversation link raised outdated Absence answers by 0.154 for Codex (range 0.08 to 0.23), 0.279 for Qwen (range 0.22 to 0.32), and 0.263 for Llama (range 0.20 to 0.31), out of 26 Absence questions.
5. Part 2: recall 0.95, precision 0.98, and 1 of 20 harmless notes wrongly blocked. This is exactly the same as the simple word for word check. Matching each note back to its conversation (tried after the fact) found all 60 links and wrongly blocked 2 of 20.
6. All AI results are early exploratory results, scored with simple text rules. They are not official MEME results.
7. Where the numbers come from: the results folders in the repository (phase7_provenance_granularity and implicit_dependency_recovery).

# Template for the next meeting

### Date


### Meeting number


### Research question this week


### How our setup works, in plain words


### What I completed since the last meeting


### Main results


### Problems or surprises


### Decisions made during meeting


### Tasks for next week


### Papers discussed


### Changes to research direction


### Important numbers to remember


