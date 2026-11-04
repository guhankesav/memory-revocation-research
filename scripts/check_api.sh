#!/usr/bin/env bash
# Step 0: one minimal authenticated request (key read from .env only). Writes results/api_check/api_check.json.
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m src.utils.api_check "$@"
