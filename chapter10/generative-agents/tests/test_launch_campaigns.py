from __future__ import annotations

import json
import os
import subprocess
import sys

import launch_campaigns

CALLS: list[list[str]] = []


class FakePopen:
    """Records launches; the "process" is this test process, so it is alive."""

    def __init__(self, command, **kwargs):
        CALLS.append(command)
        self.pid = os.getpid()


def dead_pid() -> int:
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child.wait()
    return child.pid


def launch(monkeypatch, output):
    monkeypatch.setattr(
        sys, "argv", ["launch_campaigns.py", "--upstream", str(output), "--output", str(output)]
    )
    CALLS.clear()
    assert launch_campaigns.main() == 0
    return [command[command.index("--arm") + 1] for command in CALLS]


def test_relaunch_skips_arms_that_are_still_running(monkeypatch, tmp_path):
    (tmp_path / "seed_status.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(launch_campaigns.subprocess, "Popen", FakePopen)

    assert launch(monkeypatch, tmp_path) == ["baseline", "custom_goal", "no_reflection"]
    # Running the launcher again while all three arms are alive must not start
    # a second process per arm on the same simulation directory.
    assert launch(monkeypatch, tmp_path) == []
    record = json.loads((tmp_path / "launch.json").read_text(encoding="utf-8"))
    # The skipped rows keep the live pid so the supervisor still tracks it.
    assert [row["pid"] for row in record["launches"]] == [os.getpid()] * 3


def test_relaunch_restarts_dead_arms_and_respects_supervisor_pids(monkeypatch, tmp_path):
    (tmp_path / "seed_status.json").write_text("{}", encoding="utf-8")
    gone = dead_pid()
    monkeypatch.setattr(launch_campaigns.subprocess, "Popen", FakePopen)
    (tmp_path / "launch.json").write_text(
        json.dumps({"launches": [{"arm": arm, "pid": gone} for arm in launch_campaigns.ARMS]}),
        encoding="utf-8",
    )
    # The supervisor relaunched custom_goal under a new, live pid.
    (tmp_path / "supervisor_status.json").write_text(
        json.dumps({"pids": {"baseline": None, "custom_goal": os.getpid(), "no_reflection": gone}}),
        encoding="utf-8",
    )
    assert launch(monkeypatch, tmp_path) == ["baseline", "no_reflection"]
