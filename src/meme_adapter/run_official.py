"""Phase 2: run the OFFICIAL MEME BM25 baseline unchanged on a nofiller pilot subset.

Steps (all MEME code is executed from the pinned checkout, never edited):
  1. official dataset_tools/unpack_dataset.py  -> data/meme_unpacked/nofiller_{pl,sw}/
  2. copy the first N episodes per domain       -> data/meme_subsets/<name>/{pl,sw}/
  3. validation without any API call: Del/Cas/Abs questions present, gold answers present,
     before-questions present for the trivial-pass filter -> dataset_validation.json
  4. official eval.run_agent (bm25, default model) -> agent_outputs/
  5. official eval.judge (default judge model)    -> judge/
  6. summary.json: Del/Cas/Abs pass counts (MEME trivial-pass analysis), call + token counts
     (no dollar estimates)

OPENAI_API_KEY is read ONLY from the repo's .env and injected into the MEME subprocess
environment (overriding any inherited value); it is never printed, and captured stdout/stderr
is redacted. If the key is missing, steps 1-3 still run and the run is recorded as
BLOCKED_NO_API_KEY (exit code 3). Nothing is fabricated.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

from src.meme_adapter.load import load_meme, select_episodes
from src.utils.config import load_config
from src.utils.llm import BLOCKED_STATUS, MissingAPIKeyError, read_key_from_dotenv, redact
from src.utils.logging_utils import get_logger, log_event
from src.utils.run_metadata import REPO_ROOT, environment_info, git_commit, git_is_dirty

DOM = {"personal_life": "pl", "software_project": "sw"}


def validate(episodes: list[dict[str, Any]]) -> dict[str, Any]:
    problems: list[str] = []
    counts: Counter = Counter()
    for e in episodes:
        after = e["after_questions"]["questions"]
        before = {(q["task_type"], q["entity"][0]) for q in e["before_questions"]["questions"]}
        for tt in ("Del", "Cas", "Abs"):
            qs = [q for q in after if q["task_type"] == tt]
            counts[tt] += len(qs)
            if tt in ("Del", "Cas") and not qs:
                problems.append(f"{e['episode_id']}: no {tt} after-question")
            for q in qs:
                if not q.get("gold_answer"):
                    problems.append(f"{e['episode_id']}: {tt} question without gold_answer")
                if (tt, q["entity"][0]) not in before:
                    problems.append(f"{e['episode_id']}: {tt} {q['entity'][0]} has no before-question")
    return {"n_episodes": len(episodes), "episode_ids": [e["episode_id"] for e in episodes],
            "after_question_counts": dict(counts), "problems": problems, "ok": not problems}


def run(cmd: list[str], cwd: Path, env: dict[str, str], log_prefix: Path, secret: str | None = None) -> tuple[int, float]:
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    log_prefix.with_suffix(".stdout.log").write_text(redact(p.stdout, secret))
    log_prefix.with_suffix(".stderr.log").write_text(redact(p.stderr, secret))
    return p.returncode, round(time.time() - t0, 2)


def clean_env(key: str | None) -> dict[str, str]:
    """Subprocess env: inherited env minus any provider keys, plus the .env key (if given)."""
    env = {k: v for k, v in os.environ.items() if k not in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "OPENROUTER_API_KEY")}
    if key:
        env["OPENAI_API_KEY"] = key
    env["PYTHONHASHSEED"] = "0"
    return env


def planned_calls(eps: list[dict[str, Any]]) -> dict[str, Any]:
    """BM25 has no internal LLM: answer calls = every before+after question; MEME's judge calls the
    LLM for every question except ER (substring match), incl. before-questions."""
    before = sum(len(e["before_questions"]["questions"]) for e in eps)
    after = sum(len(e["after_questions"]["questions"]) for e in eps)
    judge = sum(1 for e in eps for q in e["before_questions"]["questions"] + e["after_questions"]["questions"]
                if q["task_type"] != "ER")
    return {"answer_calls": before + after, "judge_calls": judge, "internal_llm_calls": 0,
            "note": "Exact for the official BM25 pipeline; token counts reported after the run."}


def summarize(out: Path, cfg: dict[str, Any]) -> dict[str, Any]:
    agent_files = sorted((out / "agent_outputs").glob("agent_*.json"))
    judge_files = sorted((out / "judge").glob("eval_*.json"))
    agg: dict[str, Counter] = {k: Counter() for k in ("Cas", "Abs", "Del")}
    per_hop: dict[str, Counter] = {}
    by_model: dict[str, dict[str, int]] = {}
    calls: Counter = Counter()
    for jf in judge_files:
        j = json.loads(jf.read_text())
        for k in agg:
            agg[k].update(j["trivial_analysis"].get(k, {}))
        for a in j["after_answers"]:
            tt = a["task_type"]
            if tt in ("Cas", "Abs"):
                per_hop.setdefault(f"{tt}_hop{a.get('hop')}", Counter())[a.get("pass_type", "?")] += 1
        u = j.get("judge_usage", {})
        m = by_model.setdefault(cfg["judge"]["model"], {"input_tokens": 0, "output_tokens": 0})
        m["input_tokens"] += u.get("input_tokens", 0)
        m["output_tokens"] += u.get("output_tokens", 0)
        calls["judge"] += u.get("calls", 0)
    for af in agent_files:
        a = json.loads(af.read_text())
        u = a.get("token_usage", {})
        m = by_model.setdefault(cfg["agent"]["answer_model"], {"input_tokens": 0, "output_tokens": 0})
        m["input_tokens"] += u.get("input_tokens", 0)
        m["output_tokens"] += u.get("output_tokens", 0)
        calls["answer"] += len(a.get("before_answers", [])) + len(a.get("after_answers", []))
    tasks = {}
    for k, c in agg.items():
        tot = c.get("total", 0)
        tasks[k] = {**dict(c),
                    "pass_rate_real": c.get("real_pass", 0) / tot if tot else None,
                    "pass_rate_incl_trivial": (c.get("real_pass", 0) + c.get("trivial_pass", 0)) / tot if tot else None}
    return {"n_agent_outputs": len(agent_files), "n_judged": len(judge_files), "tasks": tasks,
            "pass_type_by_hop": {k: dict(v) for k, v in per_hop.items()},
            "usage": {"calls": dict(calls), "tokens_by_model": by_model,
                      "note": "Counts only; no dollar estimate. Apply current provider pricing separately."}}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--config", default="configs/meme_pilot.yaml")
    ap.add_argument("--validate-only", action="store_true", help="Steps 1-3 only (no API calls)")
    args = ap.parse_args(argv)
    t0 = time.time()
    cfg = load_config(REPO_ROOT / args.config, required=[
        "meme_repo.path", "meme_repo.pinned_commit", "python", "dataset.path", "dataset.sha256",
        "dataset.unpack_dir", "subset", "agent.type", "agent.answer_model", "judge.model", "output_dir"])
    out = REPO_ROOT / cfg["output_dir"]
    out.mkdir(parents=True, exist_ok=True)
    log = get_logger("phase2", out / "phase2.log.jsonl")
    meme = REPO_ROOT / cfg["meme_repo"]["path"]
    code = meme / "code"
    py = str(REPO_ROOT / cfg["python"])
    head = git_commit(meme)
    if head != cfg["meme_repo"]["pinned_commit"] or git_is_dirty(meme):
        raise RuntimeError(f"MEME checkout at {head} (dirty={git_is_dirty(meme)}); expected clean "
                           f"{cfg['meme_repo']['pinned_commit']}")

    eps = select_episodes(load_meme(cfg["dataset"]["path"], cfg["dataset"]["sha256"]), dict(cfg["subset"]))
    validation = validate(eps)
    (out / "dataset_validation.json").write_text(json.dumps(validation, indent=2))
    (out / "plan.json").write_text(json.dumps({"planned_calls": planned_calls(eps),
                                               "episode_ids": validation["episode_ids"]}, indent=2))
    if not validation["ok"]:
        print(f"ERROR: dataset validation failed: {validation['problems'][:5]}", file=sys.stderr)
        return 1

    unpack = REPO_ROOT / cfg["dataset"]["unpack_dir"]
    rc, _ = run([py, "dataset_tools/unpack_dataset.py", "--input", str(REPO_ROOT / cfg["dataset"]["path"]),
                 "--output", str(unpack)], code, clean_env(None), out / "unpack")
    if rc != 0:
        print("ERROR: official unpack_dataset.py failed; see results/meme_clean/unpack.stderr.log", file=sys.stderr)
        return 1
    subset_root = REPO_ROOT / "data/meme_subsets" / f"nofiller_{cfg['subset']['personal_life']}pl_{cfg['subset']['software_project']}sw"
    for dom in ("pl", "sw"):
        d = subset_root / dom
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    for e in eps:
        dom, num = DOM[e["domain"]], int(e["episode_id"].split("_")[1])
        shutil.copy2(unpack / f"nofiller_{dom}" / f"episode_{num:03d}.json", subset_root / dom / f"episode_{num:03d}.json")

    meta: dict[str, Any] = {
        "what_this_is": "Official MEME BM25 baseline run UNCHANGED (sanity/reproduction check)",
        "meme_commit": head, "dataset": cfg["dataset"], "subset": cfg["subset"],
        "agent": cfg["agent"], "judge": cfg["judge"], "environment": environment_info(py, ["openai", "bm25s", "tiktoken"]),
    }
    if args.validate_only:
        meta.update(status="VALIDATED_ONLY", runtime_sec=round(time.time() - t0, 2))
        (out / "run_status.json").write_text(json.dumps(meta, indent=2))
        print(json.dumps(validation, indent=2)[:800])
        return 0
    try:
        key = read_key_from_dotenv("OPENAI_API_KEY")
    except MissingAPIKeyError as e:
        meta.update(status=BLOCKED_STATUS, error=str(e), planned_calls=planned_calls(eps),
                    runtime_sec=round(time.time() - t0, 2))
        (out / "run_status.json").write_text(json.dumps(meta, indent=2))
        log_event(log, "blocked", reason="no OPENAI_API_KEY")
        print(BLOCKED_STATUS, file=sys.stderr)
        return 3

    env = clean_env(key)
    agent_out, judge_out = out / "agent_outputs", out / "judge"
    steps = []
    for dom in ("pl", "sw"):
        cmd = [py, "-m", "eval.run_agent", "-d", str(subset_root / dom), "-o", str(agent_out),
               "--agent-type", cfg["agent"]["type"], "--model", cfg["agent"]["answer_model"],
               "-w", str(cfg["agent"]["workers"]), "--skip-existing"]
        if cfg["agent"].get("seed") is not None:
            cmd += ["--seed", str(cfg["agent"]["seed"])]
        rc, rt = run(cmd, code, env, out / f"run_agent_{dom}", key)
        steps.append({"step": f"run_agent_{dom}", "cmd": " ".join(cmd[1:]), "returncode": rc, "runtime_sec": rt})
        log_event(log, "step", **steps[-1])
        if rc != 0:
            break
    if all(s["returncode"] == 0 for s in steps):
        cmd = [py, "-m", "eval.judge", "-d", str(agent_out), "-o", str(judge_out),
               "--judge-model", cfg["judge"]["model"], "-w", str(cfg["judge"]["workers"])]
        rc, rt = run(cmd, code, env, out / "judge", key)
        steps.append({"step": "judge", "cmd": " ".join(cmd[1:]), "returncode": rc, "runtime_sec": rt})
        log_event(log, "step", **steps[-1])
    ok = all(s["returncode"] == 0 for s in steps)
    meta.update(status="COMPLETED" if ok else "FAILED", steps=steps, runtime_sec=round(time.time() - t0, 2))
    if ok:
        meta["results"] = summarize(out, cfg)
    (out / "summary.json").write_text(json.dumps(meta, indent=2))
    (out / "run_status.json").write_text(json.dumps({k: meta[k] for k in ("status", "steps", "runtime_sec")}, indent=2))
    print(json.dumps(meta.get("results", meta), indent=2)[:3000])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
