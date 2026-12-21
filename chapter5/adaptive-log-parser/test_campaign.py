"""Offline checks for campaign.py (no model, browser or API key needed)."""

from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

import pytest

import campaign

HERE = Path(__file__).resolve().parent
RECORDED_PARSERS = HERE / "validation" / "runs" / "20260729T212342Z-5_7-live" / "parsers"


def _run_producer(script: str, tmp_path: Path, tz: str) -> list[str]:
    path = tmp_path / "producer.py"
    path.write_text(script, encoding="utf-8")
    env = dict(os.environ, TZ=tz)
    out = subprocess.run([sys.executable, str(path)], capture_output=True, text=True,
                         timeout=30, env=env, check=True)
    return [line for line in out.stdout.splitlines() if line.strip()]


@pytest.mark.skipif(sys.platform == "win32", reason="TZ env var is POSIX-only")
@pytest.mark.parametrize("tz", ["Asia/Shanghai", "America/Los_Angeles", "UTC"])
def test_both_producers_emit_utc_regardless_of_local_timezone(tmp_path, tz):
    before = dt.datetime.now(dt.timezone.utc).replace(microsecond=0) - dt.timedelta(seconds=1)
    pipe = _run_producer(campaign.FORMATS[0]["script"], tmp_path, tz)
    bracket = _run_producer(campaign.FORMATS[1]["script"], tmp_path, tz)
    after = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=1)

    assert len(pipe) == len(bracket) == 3
    for line in pipe:
        stamp = dt.datetime.strptime(line.split("|", 1)[0], "%Y-%m-%dT%H:%M:%SZ")
        assert before <= stamp.replace(tzinfo=dt.timezone.utc) <= after, line
    for line in bracket:
        stamp = dt.datetime.fromisoformat(line[1:line.index("]")])
        assert before <= stamp <= after, line


def test_recorded_parsers_pass_safety_check():
    for path in sorted(RECORDED_PARSERS.glob("*.py")):
        campaign.assert_safe_parser(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("body", [
    "open('/tmp/x', 'w').write(line)",
    "__import__('os').system('true')",
    "eval(line)",
    "getattr(line, 'upper')()",
    "line.__class__.__mro__",
    "import os",
])
def test_safety_check_rejects_file_and_dynamic_code_access(body):
    source = f"def parse(line):\n    {body}\n    return None\n"
    with pytest.raises(ValueError):
        campaign.assert_safe_parser(source)
