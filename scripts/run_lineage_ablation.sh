#!/usr/bin/env bash
# Phase 5: exhaustive edge-removal ablation (deterministic, no API).
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m src.experiments.lineage_ablation --config "${CONFIG:-configs/meme_lineage.yaml}"
