#!/usr/bin/env bash
# Phase 2: official MEME BM25 baseline, unchanged, nofiller pilot (10 PL + 10 SW).
# Needs OPENAI_API_KEY in the environment or .env. Without it the run is recorded as BLOCKED (exit 3).
# Pass --validate-only to run the no-API dataset checks only.
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m src.meme_adapter.run_official --config "${CONFIG:-configs/meme_pilot.yaml}" "$@"
