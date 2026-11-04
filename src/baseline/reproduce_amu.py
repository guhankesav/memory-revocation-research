"""Phase 1: run the ORIGINAL AMU paper code unmodified and compare with the authors' committed results.

What this does, per experiment in configs/baseline.yaml:
  1. `git archive` the pinned commit of the authors' repo into a fresh work dir
     (the vendor checkout under external/ is never written to).
  2. Snapshot the authors' committed output files  -> <exp>/repo_committed/
  3. Run the authors' script with their pinned venv, capture stdout/stderr.
  4. Copy the regenerated output files             -> <exp>/ours/
  5. Compare byte-for-byte and metric-by-metric.

"paper_expected" in the summary is taken from the authors' COMMITTED RESULT FILES,
because the IEEE Xplore full text could not be retrieved programmatically
(see docs/reproduction_log.md). This is stated explicitly in summary.json.

Usage:
  python -m src.baseline.reproduce_amu --config configs/baseline.yaml
"""

from __future__ import annotations

import argparse
import filecmp
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time
from pathlib import Path
from typing import Any

from src.baseline.amu_metrics import EXTRACTORS, compare
from src.utils.config import load_config
from src.utils.logging_utils import get_logger, log_event
from src.utils.run_metadata import (
    REPO_ROOT,
    ProvenanceError,
    environment_info,
    git_commit,
    git_is_dirty,
)

AMU_PACKAGES = ["matplotlib", "numpy", "scipy", "pandas", "seaborn", "amu-governance"]


def archive_commit(repo: Path, commit: str, dest: Path) -> None:
    """Extract the tree of `commit` into `dest` (fresh)."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    out = subprocess.run(["git", "-C", str(repo), "archive", commit],
                         check=True, capture_output=True)
    with tarfile.open(fileobj=io.BytesIO(out.stdout)) as tf:
        tf.extractall(dest, filter="data")


def git_show(repo: Path, commit: str, path: str) -> bytes:
    return subprocess.run(["git", "-C", str(repo), "show", f"{commit}:{path}"],
                          check=True, capture_output=True).stdout


def run_one(exp: dict[str, Any], cfg: dict[str, Any], repo: Path, out_root: Path,
            python: Path, logger) -> dict[str, Any]:
    name = exp["name"]
    exp_dir = out_root / name
    if exp_dir.exists():
        shutil.rmtree(exp_dir)
    work = out_root / "_work" / name
    archive_commit(repo, cfg["amu_repo"]["pinned_commit"], work)

    overrides = exp.get("file_overrides") or {}
    for rel, commit in overrides.items():
        (work / rel).write_bytes(git_show(repo, commit, rel))
        log_event(logger, "file_override", experiment=name, file=rel, from_commit=commit)

    committed_dir = exp_dir / "repo_committed"
    ours_dir = exp_dir / "ours"
    committed_dir.mkdir(parents=True)
    ours_dir.mkdir(parents=True)
    for f in exp["outputs"]:
        src = work / f
        if not src.exists():
            raise FileNotFoundError(f"[{name}] expected committed output {f} not found in authors' repo")
        shutil.copy2(src, committed_dir / f)
        src.unlink()  # so a stale committed file can never masquerade as our output

    env = {**os.environ, "PYTHONHASHSEED": str(cfg["pythonhashseed"]), "MPLBACKEND": "Agg"}
    cmd = [str(python), exp["script"]]
    log_event(logger, "run_start", experiment=name, cmd=cmd, cwd=str(work))
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True,
                          timeout=cfg["timeout_sec"])
    runtime = round(time.time() - t0, 3)
    (exp_dir / "stdout.log").write_text(proc.stdout)
    (exp_dir / "stderr.log").write_text(proc.stderr)
    log_event(logger, "run_end", experiment=name, returncode=proc.returncode, runtime_sec=runtime)

    record: dict[str, Any] = {
        "experiment": name,
        "description": exp.get("description", ""),
        "command": " ".join(cmd),
        "cwd": "fresh `git archive` of pinned commit",
        "file_overrides": overrides,
        "returncode": proc.returncode,
        "runtime_sec": runtime,
    }
    if proc.returncode != 0:
        record["status"] = "FAILED_TO_RUN"
        record["stderr_tail"] = proc.stderr[-2000:]
        return record

    missing = [f for f in exp["outputs"] if not (work / f).exists()]
    if missing:
        record["status"] = "FAILED_NO_OUTPUT"
        record["missing_outputs"] = missing
        return record
    for f in exp["outputs"]:
        shutil.copy2(work / f, ours_dir / f)

    record["byte_identical"] = {
        f: filecmp.cmp(committed_dir / f, ours_dir / f, shallow=False) for f in exp["outputs"]
    }

    kind = exp["kind"]
    if kind == "exit_code":
        record["paper_expected"] = {"returncode": 0}
        record["our_result"] = {"returncode": proc.returncode}
        record["absolute_difference"] = {"returncode": abs(proc.returncode)}
        record["status"] = "MATCH" if proc.returncode == 0 else "MISMATCH"
        return record

    expected = EXTRACTORS[kind](committed_dir)
    ours = EXTRACTORS[kind](ours_dir)
    cmp_ = compare(expected, ours, tolerance=float(cfg["tolerance"]))
    record["paper_expected"] = expected
    record["our_result"] = ours
    record["absolute_difference"] = cmp_["absolute_difference"]
    record["mismatched_metrics"] = {
        k: {"expected": expected.get(k), "ours": ours.get(k)} for k in cmp_["mismatched_metrics"]
    }
    record["metrics_missing_on_one_side"] = cmp_["metrics_missing_on_one_side"]
    record["n_metrics_compared"] = cmp_["n_metrics"]
    record["status"] = "MATCH" if cmp_["all_match"] else "MISMATCH"
    return record


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/baseline.yaml")
    ap.add_argument("--only", nargs="*", help="Run only these experiment names")
    ap.add_argument("--skip-diagnostics", action="store_true")
    args = ap.parse_args(argv)

    cfg = load_config(REPO_ROOT / args.config if not Path(args.config).is_absolute() else args.config,
                      required=["amu_repo.path", "amu_repo.pinned_commit", "python", "experiments",
                                "output_dir", "tolerance", "timeout_sec", "pythonhashseed"])
    repo = REPO_ROOT / cfg["amu_repo"]["path"]
    out_root = REPO_ROOT / cfg["output_dir"]
    out_root.mkdir(parents=True, exist_ok=True)
    logger = get_logger("reproduce_amu", out_root / "run.log.jsonl")

    python = REPO_ROOT / cfg["python"]
    if not python.exists():
        print(f"ERROR: AMU venv python not found at {python}. Run scripts/setup.sh first.", file=sys.stderr)
        return 2
    head = git_commit(repo)
    if head != cfg["amu_repo"]["pinned_commit"]:
        raise ProvenanceError(
            f"{repo} is at {head}, config pins {cfg['amu_repo']['pinned_commit']}. "
            "Run scripts/setup.sh or update the pin deliberately.")
    if git_is_dirty(repo):
        raise ProvenanceError(f"Vendor repo {repo} has local modifications; refusing to run.")

    exps = [e for e in cfg["experiments"] if not args.only or e["name"] in args.only]
    diags = [] if args.skip_diagnostics else (cfg.get("diagnostics") or [])

    results = [run_one(e, cfg, repo, out_root, python, logger) for e in exps]
    diag_results = [run_one(e, cfg, repo, out_root, python, logger) for e in diags]
    shutil.rmtree(out_root / "_work", ignore_errors=True)

    summary = {
        "what_this_is": "OUR REPRODUCTION of ORIGINAL PAPER CODE (authors' scripts run unmodified)",
        "expected_values_source": (
            "Result files committed by the authors in the GitHub repo at the pinned commit. "
            "The IEEE Access full text was not retrievable programmatically, so paper-PDF "
            "numbers were NOT independently checked; README/RESULTS.md values are consistent "
            "with these files (see docs/reproduction_log.md)."),
        "amu_repo": {**cfg["amu_repo"], "head_commit": head},
        "pythonhashseed": cfg["pythonhashseed"],
        "tolerance": cfg["tolerance"],
        "environment": environment_info(str(python), AMU_PACKAGES),
        "experiments": results,
        "diagnostics": diag_results,
        "overall": {
            "n_experiments": len(results),
            "n_match": sum(r["status"] == "MATCH" for r in results),
            "statuses": {r["experiment"]: r["status"] for r in results},
            "diagnostic_statuses": {r["experiment"]: r["status"] for r in diag_results},
        },
    }
    (out_root / "summary.json").write_text(json.dumps(summary, indent=2))
    (out_root / "config_used.yaml").write_text(
        (REPO_ROOT / args.config).read_text() if not Path(args.config).is_absolute()
        else Path(args.config).read_text())
    log_event(logger, "done", **summary["overall"])
    print(json.dumps(summary["overall"], indent=2))
    return 0 if all(r["status"] in ("MATCH", "MISMATCH") for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
