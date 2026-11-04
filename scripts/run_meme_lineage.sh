#!/usr/bin/env bash
# Phases 3-4: export ground-truth lineage + run the complete-lineage oracle (deterministic, no API).
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m src.meme_adapter.export_ground_truth --config "${CONFIG:-configs/meme_lineage.yaml}"
.venv/bin/python -m src.experiments.complete_lineage --config "${CONFIG:-configs/meme_lineage.yaml}"
