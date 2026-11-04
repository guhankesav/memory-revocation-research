"""Unit tests for config loading, provenance, and structured logging."""
import json
import logging

import pytest

from src.utils.config import ConfigError, load_config
from src.utils.logging_utils import get_logger, log_event
from src.utils.run_metadata import ProvenanceError, git_commit, sha256_file


def test_load_config_missing_file(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.yaml")


def test_load_config_missing_key(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("a:\n  b: 1\n")
    assert load_config(p, required=["a.b"])["a"]["b"] == 1
    with pytest.raises(ConfigError, match="a.c"):
        load_config(p, required=["a.c"])


def test_git_commit_raises_outside_repo(tmp_path):
    with pytest.raises(ProvenanceError):
        git_commit(tmp_path)


def test_sha256_file(tmp_path):
    p = tmp_path / "x"
    p.write_bytes(b"abc")
    assert sha256_file(p) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_structured_log_is_json(tmp_path):
    f = tmp_path / "log.jsonl"
    lg = get_logger("t_struct", f, level=logging.INFO)
    log_event(lg, "hello", seed=3, model="m")
    rec = json.loads(f.read_text().strip().splitlines()[-1])
    assert rec["msg"] == "hello" and rec["seed"] == 3 and rec["model"] == "m"


def test_configs_parse():
    from src.utils.run_metadata import REPO_ROOT
    load_config(REPO_ROOT / "configs/baseline.yaml",
                required=["amu_repo.pinned_commit", "experiments", "tolerance"])
    load_config(REPO_ROOT / "configs/meme_pilot.yaml",
                required=["dataset.path", "dataset.sha256", "agent.type", "agent.answer_model", "judge.model"])
    from src.experiments.common import load_lineage_config
    load_lineage_config("configs/meme_lineage.yaml")
    from src.experiments.summarization_laundering import REQUIRED
    cfg = load_config(REPO_ROOT / "configs/summarization.yaml", required=REQUIRED)
    assert "experiment" not in cfg["summarizer"]["prompt"].lower() and "revoc" not in cfg["summarizer"]["prompt"].lower()
    for name in ("meme_pilot", "summarization", "phase5_readout", "meme_lineage"):
        txt = (REPO_ROOT / f"configs/{name}.yaml").read_text().lower()
        assert "usd" not in txt and "price" not in txt
