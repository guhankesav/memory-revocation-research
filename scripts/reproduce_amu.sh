#!/usr/bin/env bash
# Phase 1: run the AMU authors' original scripts unmodified and compare to their committed results.
# Output: results/baseline_reproduction/{summary.json, <experiment>/{stdout.log,stderr.log,repo_committed/,ours/}}
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m src.baseline.reproduce_amu --config "${CONFIG:-configs/baseline.yaml}" "$@"
