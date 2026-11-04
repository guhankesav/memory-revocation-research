"""Collect provenance for every run: code versions, environment, seeds, runtime."""

from __future__ import annotations

import hashlib
import importlib.metadata
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]


class ProvenanceError(RuntimeError):
    """Raised when provenance (e.g. a pinned commit) cannot be verified."""


def git_commit(path: Path) -> str:
    """Return HEAD commit hash of the git repo at `path`; raise if unavailable."""
    try:
        out = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            check=True, capture_output=True, text=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        raise ProvenanceError(f"Cannot read git commit for {path}: {e}") from e
    return out.stdout.strip()


def git_is_dirty(path: Path) -> bool:
    out = subprocess.run(
        ["git", "-C", str(path), "status", "--porcelain"],
        capture_output=True, text=True,
    )
    return bool(out.stdout.strip())


def own_repo_commit() -> str | None:
    """Commit of this research repo, or None if it has no commits yet."""
    try:
        return git_commit(REPO_ROOT)
    except ProvenanceError:
        return None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def package_versions(names: list[str], python: str | None = None) -> dict[str, str | None]:
    """Installed versions of `names`. If `python` is given, query that interpreter."""
    if python is None:
        res: dict[str, str | None] = {}
        for n in names:
            try:
                res[n] = importlib.metadata.version(n)
            except importlib.metadata.PackageNotFoundError:
                res[n] = None
        return res
    code = (
        "import json,importlib.metadata as m\n"
        "r={}\n"
        f"for n in {names!r}:\n"
        "    try: r[n]=m.version(n)\n"
        "    except m.PackageNotFoundError: r[n]=None\n"
        "print(json.dumps(r))"
    )
    import json
    out = subprocess.run([python, "-c", code], check=True, capture_output=True, text=True)
    return json.loads(out.stdout)


def python_version(python: str | None = None) -> str:
    if python is None:
        return sys.version.split()[0]
    out = subprocess.run([python, "-c", "import sys;print(sys.version.split()[0])"],
                         check=True, capture_output=True, text=True)
    return out.stdout.strip()


def environment_info(python: str | None = None, packages: list[str] | None = None) -> dict[str, Any]:
    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": python_version(python),
        "python_executable": python or sys.executable,
        "packages": package_versions(packages or [], python) if packages else {},
        "research_repo_commit": own_repo_commit(),
    }
