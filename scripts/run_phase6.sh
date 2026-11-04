#!/usr/bin/env bash
# Phase 6: summary-note provenance, four conditions. Pass --dry-run to plan without API calls.
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m src.experiments.summarization_laundering --config "${CONFIG:-configs/summarization.yaml}" "$@"
