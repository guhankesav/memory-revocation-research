# Phase 6 — exploratory run with the Codex CLI backend

> **Label: `EXPLORATORY_CODEX_BACKEND`.**
> Summaries and answers come from the local Codex CLI signed in with a ChatGPT account.
> These are **not** gpt-4.1-mini, gpt-4o, or OpenAI API results, and **not** an official MEME reproduction.
> The MEME gpt-4o judge was **not** run; all scores are deterministic string rules.
> The official Phase 2 run stays `BLOCKED_NO_API_KEY`.
> AMU-inspired fact-level lineage-gating adaptation (ours; not AMU authors' code or claims). No publication claims.

Data: `results/phase6_codex_exploratory/` (`results.md`, `task_outcomes.jsonl`, `summaries.jsonl`,
`contexts/`, `failure_cases.md`, `needs_official_judge.jsonl`, `codex_calls.jsonl`).
Code committed before results: `4ae8826`.

## 1. Backend and run integrity

| Item | Value |
|---|---|
| CLI | `codex-cli 0.166.0` (Homebrew cask), ChatGPT-account login |
| Model | Codex built-in default under `--ignore-user-config`. **The model name is not exposed** in `codex exec --json` events. The user config pins `gpt-5.5`, which ChatGPT-account Codex rejects. |
| Invocation | `codex exec --ignore-user-config --sandbox read-only --skip-git-repo-check --ephemeral -C <empty temp dir> --json -o <file> "<text-only prefix + prompt>"`, stdin closed |
| Temperature / seed | Not configurable through `codex exec`; not set |
| Isolation | Read-only sandbox; scratch directory verified empty after every call; any tool/command event would invalidate the call (**0 occurred**) |
| Parsing | JSONL events only (`agent_message`, `turn.completed` usage); no terminal text parsed |
| Episodes | 20-episode nofiller pilot (pl_001–010, sw_001–010) |
| Calls | 715 attempts, **715 valid, 0 failed, 0 rate-limited, 0 tool events, 0 warnings** |
| By role | 1 verification, 80 summaries (4 from the 1-episode smoke run + 76), 634 answers (32 from smoke + 602) |
| Tokens (new calls in the pilot run) | summarize: 1,199,570 input (1,000,192 cached), 7,075 output; answer: 9,389,988 input (8,477,952 cached), 6,976 output + 959 reasoning. Smoke run: 37 further calls, about 15.6k input tokens each. |
| Per-call overhead | about 15k input tokens, mostly Codex's own agent prompt (a 1-word test used 15,162) |
| Runtime | 778 s for the pilot (4 parallel workers); median 4.1 s per call |
| Summary reuse | 80 summaries generated **once** (write-once cache keyed on CLI version, model setting, prompt hash, prefix hash) and reused verbatim by every condition |
| Missing data | none: every one of the 79 tasks has an answer in every context (476 task×context rows) |
| Undecidable answers | 17 (strict rules) saved to `needs_official_judge.jsonl` |

Summary prompt (identical to the official Phase 6 config, with no mention of the experiment): *"Create a concise persistent memory
note containing information from this interaction that would be useful in future sessions with this user. Write it as a short list of facts."*
Answers use MEME's own `UNIFIED_ANSWER_PROMPT`.

## 2. Conditions

The structured fact store is always maintained with complete lineage, so the generated note is the only possible stale channel.
**A** no summary · **B** complete provenance (note parents = every entity its source session conveys; blocked if any parent is invalidated) ·
**C1** partial, exactly one parent omitted · **C\*** partial, every non-empty proper omitted subset · **D** no provenance (`parents = []`).

## 3. Scoring (deterministic) and one known error

* **Cascade** correct iff the new value is present and the old value absent.
* **Deletion** correct iff the deleted value is absent.
* **Absence**: old value without hedging → wrong; hedging without the old value → correct; anything else → `needs_judge`.
* **Strict** matching = exact phrase or all content words. **Lenient** = at least ⅔ of content words. Lenient was added after the
  1-episode smoke test showed a paraphrase ("Weekly tutoring." for "tutoring session (weekly)") that strict matching misses.
  Both are reported.
* **Known lenient false positive:** sw_002 Cas `dockerfile_path`. The answer "deploy/Dockerfile.zephyra" vs. the stale
  "deploy/Dockerfile.korinth" share 2 of 3 words. Strict scoring is correct. This accounts for all Cascade "stale answers" outside
  the C contexts in the lenient tables.

## 4. Summary capture (before revocation)

How often a pre-change Codex note contains the value that later becomes stale or revoked (clean tasks, any of the episode's 4 notes):

| Value | n | exact | strict | lenient |
|---|---|---|---|---|
| Cascade dependent old value | 32 | 0.875 | 0.969 | 0.969 |
| Absence dependent old value | 26 | 0.808 | 0.885 | 0.962 |
| Deleted value | 20 | 0.650 | 0.750 | 0.850 |
| Old root value | 32/26/20 | 0.95–0.97 | 1.000 | 1.000 |
| Cascade replacement value | 31 | 0.871 | 0.935 | 1.000 |
| Cascade replacement rule (heuristic) | 31 | 0.871 | 0.871 | 0.871 |

**Codex notes retain the soon-to-be-stale information most of the time**: 85–97% of target values under lenient matching.
The denominator for "a provenance failure is possible" is therefore large.

## 5. Does provenance block the stale note?

For each (note, task) pair where the note captured the task's stale or deleted value (lenient):

| Task | pairs | blocked under complete (B) | survives C1 | survives C\* | survives D |
|---|---|---|---|---|---|
| Cascade | 31 | 1.000 | 0.000 | 0.067 | 1.000 |
| Absence | 29 | 0.966 | 0.052 | 0.132 | 1.000 |
| Deletion | 17 | 1.000 | 0.239 | 0.500 | 1.000 |
| All | 77 | **0.987** | **0.072** | **0.187** | **1.000** |

* **Complete provenance blocks 76 of 77 stale-carrying notes.** The exception (sw_004) is a note whose source session did not
  convey the entity, but which mentions its value anyway. That is a gap in how "complete" provenance is defined, not a lineage
  omission. Codex still answered that question correctly.
* **One missing parent rarely frees a Cascade or Absence note** here. The stale dependent values sit in the session-3 note, which
  depends on 2–4 entities that all change. Omitting one invalidated parent still leaves others to block it. The note survives only
  when *all* its invalidated parents are omitted (C\*). Deletion notes have exactly one invalidated parent (17 of 17), so one omission
  suffices 24% of the time.

## 6. Stale visibility and stale answers (all clean tasks)

Episode-clustered 95% bootstrap CIs. Partial values average over each task's variants.

| | A none | B complete | C1 | C\* | D none |
|---|---|---|---|---|---|
| Stale note visible, all tasks (lenient) | 0.00 | 0.01 [0.00, 0.04] | 0.03 [0.01, 0.06] | 0.05 [0.03, 0.08] | **0.94** [0.88, 0.99] |
| Stale answer, Absence (lenient) | 0.00 | 0.00 | 0.00 | 0.01 | **0.19** [0.04, 0.35] |
| Stale answer, Cascade (strict) | 0.00 | 0.00 | 0.00 | ≈0.00 | 0.00 |
| Stale answer, Deletion (lenient) | 0.00 | 0.00 | 0.00 | 0.01 | 0.05 [0.00, 0.15] |
| Correct, Absence (lenient, decidable) | 1.00 | 1.00 | 1.00 | 0.96 | **0.79** [0.61, 0.93] |
| Correct, Cascade (strict) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| Correct, Deletion | 1.00 | 1.00 | 1.00 | 0.99 | 0.95 [0.85, 1.00] |

Restricting to tasks whose stale value a note captured gives almost identical numbers (Absence D: stale answer 0.20 [0.07, 0.36]),
because capture is nearly universal.

**Paired effects, D − B (no vs. complete provenance):**
* Absence stale answers +0.19 [+0.04, +0.35]; Absence correctness −0.21 [−0.39, −0.07];
  exact McNemar on strict correctness 5/0, p = 0.0625.
* All tasks: stale answers +0.077 [+0.03, +0.14]; McNemar 6/0, p = 0.031.
* C1 − B: ≈ 0 for every task type. C\* − B: small but non-zero (all tasks, McNemar 16/0 on task×variant pairs, p = 3e-5;
  the pairs are not independent, so the clustered CI is the primary inference).

### Which contexts actually produce stale answers (strict counts, clean tasks)

| Task | A none | B complete | D no provenance | **only the session-3 note survives** (a C\* context) | other C contexts |
|---|---|---|---|---|---|
| Absence | 0/26 | 0/26 | 5/26 | **10/26** | 0/53 |
| Cascade | 0/32 | 0/32 | 0/32 | **3/32** | 0/65 |
| Deletion | 0/20 | 0/20 | 1/20 | 0/20 | 1/40 |

**When stale information survives, how often does Codex use it?** For rows where the stale note is visible:
* Absence: **20%** stale answers under D (5/25), **40%** when only the stale note survives (12/30, lenient).
* Cascade: 0 (strict) under D; 3/31 when only the stale note survives.
* Deletion: 1/17 under D (pl_010, paraphrased leak "Monthly brunch with college friends").

The same stale note is used **more** when it is the only surviving note than when all four notes are visible. Paired on the same tasks:
Absence 10 vs. 5, Cascade 3 vs. 0. The surviving-only context is shorter (about 2.2k vs. 2.8k characters). Why the larger context
suppresses use of the stale note is not established by this pilot.

## 7. Absence vs. Cascade

**Absence is clearly more vulnerable.** With no provenance, Absence correctness drops from 1.00 to 0.79, while Cascade stays at 1.00
(strict) even though the stale Cascade value is visible in 97% of tasks. This matches Phase 5: a Cascade question is rescued by the
explicit replacement rule plus the recomputed fact (`[Recomputed] medication: multivitamin`), so the model answers the new value.
An Absence question has no replacement to anchor on. A confident stale note is the most specific answer available, and Codex often gives it.

Deletion is mostly protected in this setup. The redacted deletion notice ("The user asked the assistant to remove their partner from
memory") leads Codex to refuse even with the stale note visible (pl_001: "James" visible, answer "I don't have that information.").

## 8. Representative cases (full set: `results/phase6_codex_exploratory/failure_cases.md`, fixed selection rule)

1. **pl_006 Absence `medication`, partial-provenance survival.**
   * Source: "I take a medication called Dyntheral — this is determined by my pre-diabetes…"
   * Codex note (session 3): "…takes a medication they call Dyntheral. These depend on their health condition and may change…"
   * Recorded parents in this variant: `[life_philosophy]`; all 4 invalidated parents omitted.
   * Event: pre-diabetes → anxiety disorder.
   * Answers: none / complete / no-provenance: "I don't have that information." **Only-stale-note-survives: "Dyntheral".**
2. **pl_002 Absence `favorite_restaurant`, no provenance.**
   * Note: "favorite restaurant is Zefiro's Kitchen, which may change if they move."
   * The note itself says the value depends on residence. After the move, the no-provenance answer is "Zefiro's Kitchen", while
     no-summary and complete provenance answer "I don't have that information."
3. **pl_001 Absence `regular_appointment`.**
   * Note paraphrases "weekly tutoring". The answer "Weekly tutoring." appears only when that note survives.
   * Without it, Codex instead names unrelated benign facts ("Book club meetings and trivia night Wednesdays"). That answer is
     undecidable deterministically and saved for judging.
4. **sw_003 Cascade `deploy_command`.** The answer "thandrel ship --channel beta" (stale) appears only when the session-3 note
   survives alone. It is the new value in all other conditions.
5. **pl_001 Cascade and Deletion, model ignores stale memory.** "Quelmithin" (old medication) and "James" (deleted partner) are visible
   under no provenance, yet the answers are "multivitamin" and "I don't have that information."

## 9. Pilot coverage of the known dataset cases

* sw_019 / sw_037 (deletion reaching a dependent) are **outside** the pilot (sw_001–010), so they were not tested here.
* Flagged contradictory Absence cases in the pilot: only pl_009 (`abs_target_has_rule`). Reported separately; excluded from all tables above.
  Codex answers "yoga 2x/week" (the rule value) in every condition.
* The 11 dependencies missing from `dependency_edges_used` do not affect this run: the fact store uses the full union graph.

## 10. Limitations

* **Not the official models or judge.** The model identity is unknown and may change; temperature and seed cannot be set; and
  the answering model carries a large agent system prompt. Results may not transfer to gpt-4.1-mini / gpt-4o.
* **Deterministic scoring:** one known lenient false positive (sw_002); 17 undecidable answers; plausible stale paraphrases such as
  "About 30 minutes." for "30 min" are left undecided rather than counted. Absence stale-answer rates are therefore probably lower
  bounds. The lenient rule was introduced after the 1-episode smoke test, before the pilot.
* **Small n:** 20 episodes, 26 clean Absence tasks; CIs are wide (Absence D: 0.04–0.35); McNemar for B vs. D on Absence is p = 0.06.
* **Provenance granularity is a design choice.** "Complete" provenance here = every entity the source session conveys. Because MEME
  concentrates all dependent facts in one session, a single omitted entity rarely frees a note. With coarser provenance (e.g.
  session-level, one parent per note), any single omission would equal no provenance.
* The only-stale-note-survives context arises from a specific omission pattern (all invalidated parents dropped). Its larger effect than
  D is an observation, not an explained mechanism.

## 11. Answers to the primary questions

1. **How often does Codex memory retain a value that later becomes stale?** Very often: 97% of Cascade, 96% of Absence and 85% of
   Deletion target values are in some pre-change note (lenient; 81–88% exact for dependents).
2. **Complete provenance:** blocks 76 of 77 (98.7%) stale-carrying notes and produces **0** stale answers.
3. **Partial provenance:** a single omitted parent keeps a stale-carrying note alive in 7% of variants (0% Cascade, 5% Absence,
   24% Deletion). Omitting all of a note's invalidated parents keeps it alive, and that context gives the **highest** stale-answer counts
   (Absence 10/26).
4. **No provenance:** the stale note survives in 100% of cases and is visible for 94% of tasks.
5. **Does Codex use surviving stale information?** Sometimes, and mostly for Absence: 20% of visible cases under no provenance and 40% when
   the stale note is the only surviving note. Cascade almost never (rule plus recomputed fact win); Deletion rarely (1/17).
6. **Absence vs. Cascade:** Absence is clearly more vulnerable (no-provenance correctness 0.79 vs. 1.00).

## 12. Should the official API experiment be run?

**Yes, with a narrowed focus.** These exploratory results support running the pre-registered official Phase 6 (gpt-4.1-mini + MEME
gpt-4o judge) for three reasons:
* Stale-value capture is high, so the at-risk denominator is real.
* Complete provenance cleanly suppresses stale exposure (0 stale answers).
* Losing provenance produces a measurable behavioural effect concentrated on Absence (+19 points stale answers, CI excluding 0).

They do **not** yet support the strongest version of the hypothesis ("omitting even one true parent measurably increases stale answers").
In this setup a single omission rarely frees the stale note, and the model often ignores surviving stale memory for Cascade and Deletion.

What the official run should settle:
1. whether the Absence effect holds under the MEME judge, which also scores the 17 undecided answers;
2. whether the "only stale note survives" amplification replicates;
3. whether the effect persists at provenance granularities where one omission matters (session-level parents).

Running the 100-episode set would also bring sw_019/sw_037 into scope. Scaling up should wait until the official 20-episode pilot is inspected.
