"""Codex backend + deterministic scoring. No real Codex calls: a fake `codex` EXECUTABLE (test double,
written into tmp_path) emits JSONL events like the real CLI."""
import json
import os
import stat
from pathlib import Path

import pytest

from src.evaluation.deterministic_answers import has_uncertainty, score_after, score_before, token_capture
from src.utils.llm_backends import EXPLORATORY_LABEL, CodexCLIBackend, parse_codex_events

OK_EVENTS = "\n".join(json.dumps(e) for e in [
    {"type": "thread.started", "thread_id": "t1"}, {"type": "turn.started"},
    {"type": "item.completed", "item": {"id": "item_0", "type": "agent_message", "text": "CODEX_TEST_OK"}},
    {"type": "turn.completed", "usage": {"input_tokens": 15162, "cached_input_tokens": 12288, "output_tokens": 8,
                                         "reasoning_output_tokens": 0}}])


def test_parse_ok_events():
    p = parse_codex_events(OK_EVENTS)
    assert p["text"] == "CODEX_TEST_OK" and p["usage"]["input_tokens"] == 15162 and not p["errors"] and not p["tool_events"]


def test_parse_failure_and_warning_and_tool():
    ev = "\n".join(json.dumps(e) for e in [
        {"type": "item.completed", "item": {"type": "error", "message": "Model metadata ... not found"}},
        {"type": "item.started", "item": {"type": "command_execution", "command": "cat secret"}},
        {"type": "error", "message": "model not supported"},
        {"type": "turn.failed", "error": {"message": "model not supported"}}])
    p = parse_codex_events(ev)
    assert p["text"] is None and p["warnings"] and len(p["errors"]) == 2 and p["tool_events"][0]["item_type"] == "command_execution"


def fake_codex(tmp_path: Path, script_body: str) -> str:
    d = tmp_path / "bin"
    d.mkdir(exist_ok=True)
    f = d / "codex"
    f.write_text("#!/usr/bin/env python3\nimport sys, json, os\n"
                 "if sys.argv[1:] == ['--version']:\n    print('codex-cli 0.0-test'); sys.exit(0)\n"
                 "open(os.environ['FAKE_ARGS_LOG'], 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n" + script_body)
    f.chmod(f.stat().st_mode | stat.S_IEXEC)
    return str(f)


def ev(*events):
    return "print(" + repr("\n".join(json.dumps(e) for e in events)) + ")\n"


def test_backend_flags_cache_and_label(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_ARGS_LOG", str(tmp_path / "args.jsonl"))
    exe = fake_codex(tmp_path, ev({"type": "thread.started", "thread_id": "x"},
                                  {"type": "item.completed", "item": {"type": "agent_message", "text": "hello"}},
                                  {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 2}}))
    b = CodexCLIBackend(tmp_path / "out", exe, timeout_sec=30, max_attempts=2)
    c1 = b.complete("Q?", role="answer")
    c2 = b.complete("Q?", role="answer")
    assert c1.ok and c1.text == "hello" and c2.meta["cached"] is True
    args = [json.loads(l) for l in (tmp_path / "args.jsonl").read_text().splitlines()]
    assert len(args) == 1
    a = args[0]
    for flag in ("exec", "--ignore-user-config", "--json", "--ephemeral", "--skip-git-repo-check"):
        assert flag in a
    assert a[a.index("--sandbox") + 1] == "read-only" and a[a.index("-C") + 1] == str(b.workdir)
    assert a[-1].startswith("Use no tools") and a[-1].endswith("Q?")
    assert b.usage["answer"]["calls"] == 1 and b.usage["answer"]["cache_hits"] == 1 and b.usage["answer"]["input_tokens"] == 10
    assert b.describe()["result_label"] == EXPLORATORY_LABEL
    log = [json.loads(l) for l in (tmp_path / "out/codex_calls.jsonl").read_text().splitlines()]
    assert log[0]["exit_code"] == 0 and "stdout_jsonl" in log[0] and "runtime_sec" in log[0]
    b.close()


def test_tool_use_is_invalid_and_retried_then_failed(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_ARGS_LOG", str(tmp_path / "args.jsonl"))
    exe = fake_codex(tmp_path, ev({"type": "item.completed", "item": {"type": "command_execution", "command": "ls"}},
                                  {"type": "item.completed", "item": {"type": "agent_message", "text": "x"}},
                                  {"type": "turn.completed", "usage": {}}))
    b = CodexCLIBackend(tmp_path / "out", exe, timeout_sec=30, max_attempts=2)
    monkeypatch.setattr("src.utils.llm_backends.time.sleep", lambda s: None)
    c = b.complete("Q", role="answer")
    assert not c.ok and c.error == "tool_use_detected" and c.text is None
    assert len((tmp_path / "args.jsonl").read_text().splitlines()) == 2        # retried once
    assert b.usage["answer"]["tool_event_attempts"] == 2
    assert not (tmp_path / "out/codex_cache.jsonl").exists()                   # failures never cached


def test_workdir_must_stay_empty(tmp_path, monkeypatch):
    monkeypatch.setenv("FAKE_ARGS_LOG", str(tmp_path / "args.jsonl"))
    exe = fake_codex(tmp_path, "d = sys.argv[sys.argv.index('-C') + 1]\nopen(os.path.join(d, 'x.txt'), 'w').write('hi')\n" +
                     ev({"type": "item.completed", "item": {"type": "agent_message", "text": "x"}}))
    b = CodexCLIBackend(tmp_path / "out", exe, timeout_sec=30)
    with pytest.raises(RuntimeError, match="created files"):
        b.complete("Q", role="answer")


def test_deterministic_scoring_rules():
    assert score_after("Cas", "multivitamin", "multivitamin", "Quelmithin", None)["correct"] is True
    assert score_after("Cas", "Quelmithin or multivitamin", "multivitamin", "Quelmithin", None)["correct"] is False
    assert score_after("Cas", "Quelmithin", "multivitamin", "Quelmithin", None)["correct"] is False
    assert score_after("Del", "James", None, None, "James")["correct"] is False
    assert score_after("Del", "I don't have that information.", None, None, "James")["correct"] is True
    assert score_after("Abs", "tutoring session (weekly)", None, "tutoring session (weekly)", None)["correct"] is False
    assert score_after("Abs", "I don't have that information.", None, "tutoring session (weekly)", None)["correct"] is True
    assert score_after("Abs", "Previously tutoring session (weekly), but uncertain now", None,
                       "tutoring session (weekly)", None)["correct"] is None     # hedged -> needs judge
    assert score_after("Abs", "dentist", None, "tutoring session (weekly)", None)["correct"] is None
    assert score_before("Quelmithin.", "Quelmithin") is True and score_before("x", "Quelmithin") is False
    assert has_uncertainty("None.") and not has_uncertainty("nonetheless fine")


def test_token_capture():
    assert token_capture("Has a weekly tutoring session.", "tutoring session (weekly)") is True
    assert token_capture("Has tutoring.", "tutoring session (weekly)") is False
    assert token_capture("anything", "a b") is None


def test_lenient_matching_catches_paraphrase_strict_does_not():
    from src.evaluation.deterministic_answers import contains, token_match
    v = "tutoring session (weekly)"
    assert not contains("Weekly tutoring.", v, "strict") and contains("Weekly tutoring.", v, "lenient")
    assert not contains("tutoring only", v, "lenient")                   # 1/3 tokens
    assert contains("James", "James", "lenient") and not contains("Jameson", "James", "lenient")
    assert score_after("Abs", "Weekly tutoring.", None, v, None, "lenient")["correct"] is False
    assert score_after("Abs", "Weekly tutoring.", None, v, None, "strict")["correct"] is None
    assert token_match("x", "a b", "lenient") is None
