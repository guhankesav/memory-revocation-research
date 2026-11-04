"""Load the official MEME dataset file with integrity checks (never modifies it)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.utils.run_metadata import REPO_ROOT, sha256_file


class DatasetError(RuntimeError):
    pass


def pinned_dataset_info() -> dict[str, Any]:
    pins = json.loads((REPO_ROOT / "external/PINNED_COMMITS.json").read_text())
    return pins["meme_dataset"]


def load_meme(path: Path | str, expected_sha256: str | None = None) -> list[dict[str, Any]]:
    p = Path(path)
    if not p.is_absolute():
        p = REPO_ROOT / p
    if not p.is_file():
        raise DatasetError(f"MEME dataset not found at {p}. Run scripts/setup.sh.")
    if expected_sha256 is not None:
        got = sha256_file(p)
        if got != expected_sha256:
            raise DatasetError(f"sha256 mismatch for {p}: {got} != {expected_sha256}")
    data = json.loads(p.read_text())
    if not isinstance(data, list) or not data:
        raise DatasetError(f"{p} is not a non-empty list of episodes")
    return data


def select_episodes(episodes: list[dict[str, Any]], per_domain: dict[str, int] | None) -> list[dict[str, Any]]:
    """Deterministic subset: the first N episode ids (sorted) of each domain. None = all."""
    eps = sorted(episodes, key=lambda e: e["episode_id"])
    if per_domain is None:
        return eps
    out: list[dict[str, Any]] = []
    for dom, n in per_domain.items():
        dom_eps = [e for e in eps if e["domain"] == dom]
        if len(dom_eps) < n:
            raise DatasetError(f"Requested {n} {dom} episodes, only {len(dom_eps)} available")
        out.extend(dom_eps[:n])
    return out
