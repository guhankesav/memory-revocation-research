# memory-revocation-research

**Research question:** How robust is lineage-based memory revocation when the recorded
lineage between a source and its derived memories becomes incomplete?

| Phase | What | Status |
|---|---|---|
| 0 | Repo setup, pinned vendor code, environments | ✅ done |
| 1 | Reproduce the published AMU baseline (original code) | ✅ done, see `docs/reproduction_log.md` |
| 2 | Official MEME BM25 run on nofiller pilot (10 PL + 10 SW) | ⏸ blocked: needs `OPENAI_API_KEY` |
| 3 | Ground-truth lineage graph from MEME metadata | ⏸ waiting on design decisions D1–D5 |
| 4 | Perfect-lineage revocation baseline | not started |
| 5 | Random edge-removal ablation | not started |
| 6 | Summarization provenance-loss experiment | not started |

## Provenance labels used everywhere

* **ORIGINAL PAPER CODE**: `external/lineage_aware_memory` (Sangaraju & Vissa, IEEE Access 2026)
  and `external/meme` (Jung et al., 2026). Cloned at pinned commits, never edited.
* **OUR REPRODUCTION**: `src/baseline/reproduce_amu.py` runs the AMU authors' scripts unmodified.
* **OUR MEME ADAPTATION**: lineage-gated revocation on MEME. This is *our* adaptation of the AMU
  derivation-gating principle and is **not** code or a claim from the AMU authors.
* **OUR NEW EXPERIMENT**: lineage ablation and summarization laundering.

## Layout

```
configs/        baseline.yaml (Phase 1), meme_pilot.yaml (Phase 2 draft)
docs/           baseline_notes.md, reproduction_log.md, experimental_design.md
external/       PINNED_COMMITS.json + vendor clones (git-ignored)
src/baseline/   reproduce_amu.py, amu_metrics.py
src/utils/      structured logging, config loading, run provenance
src/{meme_adapter,lineage,experiments,evaluation}/   (Phases 2–6)
scripts/        setup.sh, reproduce_amu.sh, run_meme_*.sh, run_lineage_ablation.sh
results/        machine-readable outputs per phase
tests/          pytest
```

## Reproduce from scratch

Requirements: git, [uv](https://docs.astral.sh/uv/) (it fetches Python 3.12), and network access.

```bash
./scripts/setup.sh          # clone pinned vendor commits, build .venv + .venvs/{amu,meme},
                            # download meme_nofiller.json (pinned HF revision, sha256-checked)
.venv/bin/python -m pytest  # unit tests
./scripts/reproduce_amu.sh  # Phase 1: no API key, about 2 s
```

`SKIP_MEME=1 ./scripts/setup.sh` skips the MEME venv if you only need Phase 1.

### Phase 1 outputs

`results/baseline_reproduction/`
* `summary.json`: per experiment `paper_expected`, `our_result`, `absolute_difference`,
  `byte_identical`, status, runtime, and the environment (package versions, Python, vendor commit).
* `<experiment>/stdout.log`, `stderr.log`, `repo_committed/` (authors' files), `ours/` (regenerated).
* `config_used.yaml`, `run.log.jsonl` (structured log).

"Expected" values are the authors' **committed result files**. The paper PDF could not be
fetched programmatically, so it has not been cross-checked yet (see `docs/reproduction_log.md`).

### Phases 2+

Copy `.env.example` to `.env` and set `OPENAI_API_KEY`. Never commit `.env`.
`scripts/run_meme_*.sh` and `scripts/run_lineage_ablation.sh` currently exit with an
explicit "not implemented" error on purpose.

## Determinism

* AMU scripts seed themselves (seed 42 and seeds 0–29). We fix `PYTHONHASHSEED=0` and have
  verified that outputs are identical under other hash seeds.
* Vendor code and dataset are pinned by commit, HF revision, and sha256 (`external/PINNED_COMMITS.json`).
* Every run records model, temperature, seed, dataset config, episode count, vendor commits,
  runtime, and API usage where applicable.
