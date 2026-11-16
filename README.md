# memory-revocation-research

**Research question:** How robust is lineage-based memory revocation when the recorded
lineage between a source and its derived memories becomes incomplete?

| Phase | What | Status |
|---|---|---|
| 0 | Repo setup, pinned vendor code, environments | ✅ done |
| 1 | Reproduce the published AMU baseline (original code) | ✅ done, see `docs/reproduction_log.md` |
| 2 | Official MEME BM25 run on nofiller pilot (10 PL + 10 SW) | ⏸ implemented + validated; run blocked on `OPENAI_API_KEY` |
| 3 | Controlled fact-level store from MEME ground truth | ✅ done |
| 4 | Complete-lineage oracle (AMU-inspired adaptation) | ✅ done |
| 5 | Exhaustive edge-removal ablation | ✅ done, see `docs/baseline_findings.md` |
| 6 | Summary-note provenance, 4 conditions (none / complete / partial / no provenance) | ⏸ prepared + tested; blocked on `OPENAI_API_KEY` |
| 6x | Phase 6 EXPLORATORY Codex CLI pilot (not official) | ✅ done, see `docs/phase6_codex_exploratory.md` |
| 7 | Provenance granularity (entity / session / two-level), Codex + Qwen 2.5 7B + Llama 3.2 3B | ✅ GO, see `docs/phase7_provenance_granularity_findings.md` |
| P2 | ImplicitDependencyRecovery, first baseline | ✅ done (ties lexical baseline), see `docs/implicit_dependency_recovery_findings.md` |
| 5b | Optional LLM read-out of Phase 5 stores | ⏸ pre-registered (`docs/phase5_llm_readout_sampling.md`); blocked on key |

**Start here:** `docs/PROJECT_OVERVIEW.md` (architecture diagram, phase history, all decision answers).

## Terminology used everywhere

* **Published AMU baseline reproduction**: Phase 1, the AMU authors' scripts (`external/lineage_aware_memory`,
  Sangaraju & Vissa, IEEE Access 2026) run unmodified by `src/baseline/reproduce_amu.py`.
* **AMU-inspired fact-level lineage-gating adaptation**: our MEME experiments (Phases 3–6). It borrows AMU's
  *principle* (decide usability from recorded derivation lineage). It is **not** a feature implemented or evaluated by
  the AMU authors, whose system is lineage-gated *read-time authorization*, not revocation.
* The two "lineage completeness" definitions differ: AMU = fraction of columns recorded per derivation step;
  ours = fraction of semantic fact-dependency edges recorded.
* Vendor code (`external/`, incl. MEME `SeokwonJung-Jay/MEME-public`) is pinned and never edited.

## Layout

```
configs/        baseline.yaml (P1), meme_pilot.yaml (P2), meme_lineage.yaml (P3-5), summarization.yaml (P6)
docs/           baseline_notes.md, reproduction_log.md, experimental_design.md, baseline_findings.md
external/       PINNED_COMMITS.json + vendor clones (git-ignored)
src/baseline/   reproduce_amu.py, amu_metrics.py
src/utils/      structured logging, config loading, run provenance
src/lineage/    graph.py (generic lineage DAG)
src/meme_adapter/  load, build_store (P3), export_ground_truth (P3), run_official (P2)
src/baseline/perfect_lineage.py   maintenance under recorded lineage (P4/5)
src/evaluation/metrics.py         deterministic state-level metrics
src/experiments/  complete_lineage (P4), lineage_ablation (P5), summarization_laundering (P6)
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

### Phases 3–5 (deterministic, no API key, about 10 s)

```bash
./scripts/run_meme_lineage.sh       # Phase 3 ground truth -> results/meme_lineage/, Phase 4 oracle
./scripts/run_lineage_ablation.sh   # Phase 5 -> results/lineage_ablation/, plots/
```

### Phases 2, 6 and the Phase 5 read-out (need `OPENAI_API_KEY`)

The key is read **only** from `.env` (never from shell variables or CLI options) and is never printed or logged:

```bash
cp .env.example .env && open -e .env      # set OPENAI_API_KEY=...
grep -c '^OPENAI_API_KEY=.' .env          # should print 1
```

Run order (pilot first; do not scale to 100 episodes before inspecting the pilot):

```bash
./scripts/check_api.sh                    # Step 0: one minimal request -> results/api_check/api_check.json
./scripts/run_meme_clean.sh               # Phase 2: official MEME BM25 + judge, 20 episodes
./scripts/run_phase6.sh --dry-run         # plan (no API)
./scripts/run_phase6.sh                   # Phase 6 pilot -> results/summarization_laundering/
./scripts/run_phase5_readout.sh           # optional, pre-registered manifest -> results/phase5_llm_readout/
```

Without a key, every entry point writes `BLOCKED_NO_API_KEY` and exits 3. Nothing is synthesized.
LLM calls are cached on disk; failures go to `llm_failures.jsonl`. Usage is reported as call and token counts
per role. No dollar estimates are computed.

## Determinism

* AMU scripts seed themselves (seed 42 and seeds 0–29). We fix `PYTHONHASHSEED=0` and have
  verified that outputs are identical under other hash seeds.
* Vendor code and dataset are pinned by commit, HF revision, and sha256 (`external/PINNED_COMMITS.json`).
* Every run records model, temperature, seed, dataset config, episode count, vendor commits,
  runtime, and API usage where applicable.
