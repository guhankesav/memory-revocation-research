#!/usr/bin/env bash
# One-time environment setup. Idempotent; safe to re-run.
#   - clones vendor repos at pinned commits (external/PINNED_COMMITS.json)
#   - .venv          : our research code (Python 3.12)
#   - .venvs/amu     : AMU authors' exact requirements.txt (Phase 1)
#   - .venvs/meme    : MEME authors' code/requirements.txt (Phase 2+; skip with SKIP_MEME=1)
#   - downloads meme_nofiller.json at a pinned HF revision and verifies sha256
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
PY_VERSION="${PY_VERSION:-3.12}"

command -v uv >/dev/null || { echo "ERROR: uv not found (https://docs.astral.sh/uv/). Install it or adapt this script to python -m venv." >&2; exit 1; }

pin() { python3 -c "import json,sys;d=json.load(open('external/PINNED_COMMITS.json'));print(d['$1']['$2'])"; }

clone_pinned() {
  local name="$1" url commit
  url="$(pin "$name" url)"; commit="$(pin "$name" commit)"
  if [ ! -d "external/$name/.git" ]; then
    git clone --quiet "$url" "external/$name"
  fi
  git -C "external/$name" fetch --quiet origin || true
  git -C "external/$name" checkout --quiet "$commit"
  local head; head="$(git -C "external/$name" rev-parse HEAD)"
  [ "$head" = "$commit" ] || { echo "ERROR: external/$name at $head, expected $commit" >&2; exit 1; }
  echo "external/$name @ $commit"
}

clone_pinned lineage_aware_memory
clone_pinned meme

[ -d .venv ] || uv venv --python "$PY_VERSION" .venv
uv pip install --python .venv/bin/python -e ".[dev]"

[ -d .venvs/amu ] || uv venv --python "$PY_VERSION" .venvs/amu
uv pip install --python .venvs/amu/bin/python -r external/lineage_aware_memory/requirements.txt

if [ "${SKIP_MEME:-0}" != "1" ]; then
  [ -d .venvs/meme ] || uv venv --python "$PY_VERSION" .venvs/meme
  uv pip install --python .venvs/meme/bin/python -r external/meme/code/requirements.txt
fi

.venv/bin/python - <<'PY'
import json, hashlib, pathlib
from huggingface_hub import hf_hub_download
pins = json.load(open("external/PINNED_COMMITS.json"))["meme_dataset"]
for fname, sha in pins["files"].items():
    p = pathlib.Path(hf_hub_download(pins["hf_repo"], fname, repo_type="dataset",
                                     revision=pins["revision"], local_dir="data/meme_raw"))
    got = hashlib.sha256(p.read_bytes()).hexdigest()
    if got != sha:
        raise SystemExit(f"ERROR: sha256 mismatch for {fname}: {got} != {sha}")
    print(f"{fname} OK ({sha[:12]}...)")
PY
echo "Setup complete."
