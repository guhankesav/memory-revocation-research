# Reproduction log

Chronological log of what we ran, what happened, and how it compares to the source.
Labels: **Published AMU baseline reproduction** = our unmodified execution of the AMU authors' scripts
(Phase 1; its frozen `summary.json` uses the older wording "OUR REPRODUCTION of ORIGINAL PAPER CODE").
**AMU-inspired fact-level lineage-gating adaptation** = our MEME experiments (Phases 3–6). That is not a
feature implemented or evaluated by the AMU authors, whose system is lineage-gated read-time authorization,
not revocation.

---

## 2026-11-03 — Phase 1: AMU baseline (Sangaraju & Vissa, IEEE Access 2026)

### Source of "expected" numbers

* We tried to read the paper through `doi.org/10.1109/ACCESS.2026.3730363` and
  `ieeexplore.ieee.org/document/11677041`. Both returned an empty HTTP 202
  automated-access response, so **the paper PDF was not read**.
* Expected values therefore come from the **result files the authors committed** at the
  pinned commit (`results.csv`, `sweep_summary.csv`, `sweep_raw.json`,
  `tpch_results.json`, `degradation_results.json`, `adversarial_lineage_results.json`).
  The README/RESULTS.md headline numbers agree with these files: 18.8 ± 3.7 % naive
  leak, 0.0 % lineage-aware leak, 82.6 ± 2.3 % reuse, TPC-H 25.5 ± 4.5 % / 81.5 ± 4.8 %,
  and degradation 16.3 % / 10.3 % at c = 0.5.
* **To do (manual):** download the PDF in a browser, put it at `docs/papers/amu_ieee_access_2026.pdf`
  (git-ignored if licensing requires), and check Table/Figure numbers against
  `summary.json`. Until then, describe this as "reproduced the repository's
  published results", not "reproduced the paper's numbers".

### Environment

* macOS 27.0.1 arm64, Python 3.12.14 (via `uv`), `.venvs/amu` built from the authors'
  `requirements.txt` exactly: matplotlib 3.10.9, numpy 2.2.6, scipy 1.15.3,
  pandas 2.3.3, seaborn 0.13.2, amu-governance 0.1.2 (resolved from `>=0.1.0`).
* The core simulation scripts use only the standard library. Seeds are set by the authors'
  scripts (`random.seed(42)` single run; seeds 0–29 for sweeps). We set
  `PYTHONHASHSEED=0` and separately checked that results do not depend on it (below).

### Commands

```bash
./scripts/setup.sh            # clones pinned commits, builds venvs, downloads MEME nofiller
./scripts/reproduce_amu.sh    # = .venv/bin/python -m src.baseline.reproduce_amu --config configs/baseline.yaml
```

For each experiment, the harness `git archive`s the pinned commit into a fresh
`results/baseline_reproduction/_work/<exp>/`, moves the committed output files to
`<exp>/repo_committed/` (so a stale file can never count as our output), runs
`python <script>`, copies the regenerated files to `<exp>/ours/`, and compares them
both byte-for-byte and metric-by-metric (tolerance 0). The vendor checkout under
`external/` is never written to.

### Results (`results/baseline_reproduction/summary.json`)

| Experiment (authors' script) | Metrics compared | Byte-identical output | Status |
|---|---|---|---|
| `simulate.py`: seed 42 + 30-seed sweep | 25 | `sweep_summary.csv` ✓, `sweep_raw.json` ✓, `results.csv` ✗ | MISMATCH (1 metric, explained below) |
| `tpch_experiment.py`: 30 seeds | 10 | ✓ | MATCH |
| `degradation_experiment.py`: 5 levels × 30 seeds × 2 schemas | 40 | ✓ | MATCH |
| `adversarial_lineage_experiment.py` (post-publication addendum) | 6 | ✓ | MATCH |
| `test_package_conformance.py` | exit code | n/a | MATCH ("PASSED … across 30 seeds") |

Headline numbers we regenerated:

| | Naive | Lineage-aware |
|---|---|---|
| Leak, synthetic, 30 seeds | 18.8 ± 3.65 % | 0.0 ± 0.0 % |
| Reuse, synthetic, 30 seeds | 95.8 ± 0.0 % | 82.61 ± 2.29 % |
| Leak, TPC-H, 30 seeds | 25.46 ± 4.49 % | 0.0 ± 0.0 % |
| Reuse, TPC-H, 30 seeds | 95.8 ± 0.0 % | 81.55 ± 4.77 % |

| Completeness | 0.5 | 0.75 | 0.9 | 0.95 | 1.0 |
|---|---|---|---|---|---|
| Leak %, synthetic | 16.28 ± 3.3 | 0.0 | 0.0 | 0.0 | 0.0 |
| Leak %, TPC-H | 10.28 | 0.86 | 0.0 | 0.0 | 0.0 |

Addendum: stock gate 32.67 ± 9.29 % leak, transitive closure 0.0 %.

### The one difference, and why it happens

`results.csv` (single seed 42) reports `lineage_aware.blocked_count = 15`. We get **19**.
Leak and reuse are identical.

Investigation:
1. `git log` shows `results.csv` was last written in the initial commit `92a34d9`
   (2026-06-25). `systems.py` was later changed in `5461c2b` (2026-09-18). That
   change, documented in the code as "POST-PUBLICATION CORRECTION (extension_paper
   Group C4)", fixes `blocked` being hard-coded to `False` when an older safe
   candidate is served after a newer unsafe one was skipped. The authors note
   that `leaked` was never affected.
2. Controlled check (`diagnostics.simulate_with_original_systems_py` in
   `configs/baseline.yaml`): we re-ran `simulate.py` using the authors' own
   `systems.py` from `92a34d9`, with nothing else changed. All three output files then
   come out **byte-identical** to the committed ones, including `blocked_count = 15`.

Conclusion: the gap comes from an author-side change to a diagnostic counter after the
committed `results.csv` was produced. It is not an environment problem, and it does not
affect any safety or reuse number. `RESULTS.md` still says "blocks 15 of 120"; under the
current code that number is 19. We did not tune anything.

### Robustness checks

* `PYTHONHASHSEED` ∈ {0, 1, 987, random}: `degradation_results.json` and
  `tpch_results.json` are byte-identical in every case.
* Runtime: about 1–2 s total, so cost is negligible.

### Not run (deliberately)

* `fuzzy_experiment.py` (conflict detection; not relevant to revocation).
* `benchmark_runtime.py` (wall-clock µs, so not reproducible bit-for-bit).
* `stats_analysis.py`, `gen_figures.py` (derived from files we already matched).
* `real_agent/` (needs an LLM + SQLite agent) and `extension_paper/` (follow-on paper).

### Verdict

**OUR REPRODUCTION** regenerates every committed result file of the five experiments
we ran exactly. The only exception is one diagnostic counter, and running the authors'
historical code reproduces that file exactly too. This is a successful reproduction of
the **repository's** published results. Whether these match the **paper PDF** is still
unverified (see the to-do above).

---

## 2026-11-03 — Phase 2: official MEME BM25 baseline (nofiller pilot) — BLOCKED

* Command: `./scripts/run_meme_clean.sh` (→ `src/meme_adapter/run_official.py`, config `configs/meme_pilot.yaml`).
* Configuration = pinned MEME defaults, no substitutions: `--agent-type bm25` (top-k 5), answer model
  `gpt-4.1-mini` (temperature 0, from MEME `agents/base.py`), judge `gpt-4o` (temperature 0), no seed
  (the main-table script passes none). MEME @ `a4f10db`.
* Succeeded (no API needed): the official `dataset_tools/unpack_dataset.py`; deterministic subset of the first
  10 PL + first 10 SW episodes (`data/meme_subsets/nofiller_10pl_10sw/`); validation that every selected
  episode has Del and Cas after-questions with gold answers and matching before-questions (20 Del, 32 Cas,
  27 Abs; 0 problems) → `results/meme_clean/dataset_validation.json`. `eval.run_agent --help` and
  `eval.judge --help` start in `.venvs/meme`.
* Blocked: `OPENAI_API_KEY` is not set in the environment or in `.env`. The run is recorded as
  `BLOCKED_NO_API_KEY` in `results/meme_clean/run_status.json`. No predictions or judge outputs exist yet.
  Planned calls (exact, from `plan.json`): 238 answer + 198 judge; no dollar estimate is made.

## 2026-11-03 — Phases 3–5: controlled store, complete-lineage oracle, edge ablation (deterministic)

* Commands: `./scripts/run_meme_lineage.sh` (Phases 3+4), `./scripts/run_lineage_ablation.sh` (Phase 5).
  Config `configs/meme_lineage.yaml`. No LLM calls. Runtime about 10 s in total.
* Dataset audit findings (all documented in `experimental_design.md`, none patched):
  11 fact-declared edges are missing from `dependency_edges_used`; 10 Absence items contradict a declared
  replacement rule; pl_030 has one Cascade with gold equal to the old value and one Absence target never stated.
  All 100 deletion requests contain the deleted value (redacted in the store).
* Bug found and fixed during the run: Phase 4's summary double-counted Deletion tasks (n=200 instead of 100;
  accuracy unaffected). Regression test added. A stale-state definition was also refined so that a
  rule recomputing a value to the same string is not counted as stale.
* Results: see `baseline_findings.md`.

## 2026-11-03 — Phase 6: summarization provenance loss — BLOCKED

* Command: `.venv/bin/python -m src.experiments.summarization_laundering --config configs/summarization.yaml`.
* Dry run planned 80 summaries, 474 answer calls and about 474 judge calls for the 20-episode pilot.
* Blocked on `OPENAI_API_KEY` (`results/summarization_laundering/run_status.json`). Logic is unit-tested with a
  test double only; no results exist.

## 2026-11-03 — Preparation without API (Phase 6 four conditions, Step 0, Phase 5 read-out)

* No API calls were made. Phase 1 and the Phase 3–5 outputs were not modified (verified with `git status`).
* Key handling hardened: `.env` only; exit `BLOCKED_NO_API_KEY` (code 3) when missing. Confirmed for
  `scripts/check_api.sh`, `scripts/run_meme_clean.sh`, `scripts/run_phase6.sh`, `scripts/run_phase5_readout.sh`.
* Dollar estimates and price tables were removed from code, configs, and docs; usage is now call and token counts per role.
* Phase 6 was extended to four conditions with exhaustive partial-provenance enumeration, write-once summaries,
  exact and semantic capture, contexts saved before answering, and the failure-case generator.
* Phase 5 read-out pre-registered; manifest generated with `--make-manifest` (no API call).
* Commands run: `./scripts/run_meme_clean.sh --validate-only`, `./scripts/run_phase6.sh --dry-run`,
  `./scripts/run_phase5_readout.sh --dry-run`, `.venv/bin/python -m src.experiments.phase5_readout --make-manifest`,
  plus the blocked runs of each entry point; `.venv/bin/python -m pytest` → 48 passed.

## 2026-11-04 — Phase 6 EXPLORATORY_CODEX_BACKEND pilot (not official)

* Codex CLI 0.166.0 installed with `brew install --cask codex`; ChatGPT login refreshed by the user. The test call returned
  `CODEX_TEST_OK` only with `--ignore-user-config` (the user config's `gpt-5.5` is rejected for ChatGPT accounts).
* Code committed before results (`4ae8826`). Command: `.venv/bin/python -m src.experiments.phase6_codex`
  (smoke: `--limit-episodes 1`). 715 calls, 0 failures, 0 tool events; 778 s.
* Post-smoke refinement (before the pilot): lenient token matching added alongside strict matching.
  Post-pilot reporting fixes (no new calls): failure-case category renamed from `single_omission_stale` to
  `partial_provenance_stale`, because those contexts omit all invalidated parents, not one; the partial column now shows the
  surviving partial context.
* Report: `docs/phase6_codex_exploratory.md`. The official Phase 2 run remains `BLOCKED_NO_API_KEY`.
