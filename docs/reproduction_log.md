# Reproduction log

Chronological log of what we ran, what happened, and how it compares to the source.
Labels: **ORIGINAL PAPER CODE** = authors' scripts, unmodified. **OUR REPRODUCTION** =
our execution of them.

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
