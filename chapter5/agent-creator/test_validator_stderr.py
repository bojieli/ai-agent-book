from __future__ import annotations

import validator
from validator import validate_agent

_MAIN = '''import json
import logging
import sys

logging.basicConfig(level=logging.INFO)
logging.info("calling model")
if "--crash" in sys.argv[2]:
    raise RuntimeError("boom")
print(json.dumps({"ok": True, "answer": "APPROVED", "messages": [], "usage": {}}))
'''


def _agent(tmp_path, monkeypatch):
    for name in ("agent.py", "domain_tools.py"):
        (tmp_path / name).write_text("", encoding="utf-8")
    (tmp_path / "main.py").write_text(_MAIN, encoding="utf-8")
    (tmp_path / "test_ok.py").write_text("def test_ok():\n    pass\n", encoding="utf-8")
    monkeypatch.setattr(validator, "_structural_check", lambda root: (True, []))


def test_stderr_logging_does_not_break_the_stdout_json(tmp_path, monkeypatch):
    _agent(tmp_path, monkeypatch)

    report = validate_agent(tmp_path, live_task="review", timeout=30)

    result = report.live_cases[0]["raw_result"]
    assert "parse_error" not in result
    assert result["answer"] == "APPROVED"
    assert report.live_cases[0]["checks"]["agent_reported_ok"] is True


def test_crash_traceback_is_kept_for_diagnosis(tmp_path, monkeypatch):
    _agent(tmp_path, monkeypatch)

    report = validate_agent(tmp_path, live_task="--crash", timeout=30)

    result = report.live_cases[0]["raw_result"]
    assert "parse_error" in result
    assert "RuntimeError: boom" in result["raw_stderr"]
