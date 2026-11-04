#!/usr/bin/env bash
# Optional Phase 5 LLM read-out on the PRE-REGISTERED manifest (docs/phase5_llm_readout_sampling.md).
# --dry-run plans calls; the manifest already exists and is never regenerated.
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m src.experiments.phase5_readout --config "${CONFIG:-configs/phase5_readout.yaml}" "$@"
