"""A child left running in the background must not outlive code_interpreter's timeout."""

import asyncio
import os
import signal
import time

import psutil
import pytest
from multilang_executor import ExecutionStatus, LanguageExecutor

pytestmark = pytest.mark.skipif(os.name == "nt", reason="process groups are POSIX-only")


def _alive(pid):
    try:
        return psutil.Process(pid).status() != psutil.STATUS_ZOMBIE
    except psutil.NoSuchProcess:
        return False


@pytest.mark.parametrize(
    ("code", "language"),
    [
        ("sleep 20 &\necho $! > {pid_file}\n", "bash"),
        (
            (
                "import subprocess\n"
                "open({pid_file!r}, 'w').write(str(subprocess.Popen(['sleep', '20']).pid))\n"
            ),
            "python",
        ),
    ],
    ids=["bash", "python"],
)
def test_background_child_is_killed_at_timeout(tmp_path, code, language):
    pid_file = tmp_path / "child.pid"
    started = time.monotonic()
    result = asyncio.run(
        LanguageExecutor(workspace_dir=str(tmp_path)).execute_code(
            code.format(pid_file=str(pid_file)), language, timeout=1
        )
    )
    elapsed = time.monotonic() - started

    pid = int(pid_file.read_text())
    try:
        assert result["status"] == ExecutionStatus.TIMEOUT
        assert elapsed < 10
        time.sleep(0.2)
        assert not _alive(pid)
    finally:
        if _alive(pid):
            os.kill(pid, signal.SIGKILL)


def test_child_that_leaves_the_group_does_not_block_the_timeout(tmp_path):
    pid_file = tmp_path / "child.pid"
    code = (
        "import subprocess\n"
        "child = subprocess.Popen(['sleep', '20'], start_new_session=True)\n"
        f"open({str(pid_file)!r}, 'w').write(str(child.pid))\n"
        "child.wait()\n"
    )
    started = time.monotonic()
    result = asyncio.run(
        LanguageExecutor(workspace_dir=str(tmp_path)).execute_code(code, "python", timeout=1)
    )
    elapsed = time.monotonic() - started

    pid = int(pid_file.read_text())
    if _alive(pid):
        os.kill(pid, signal.SIGKILL)
    assert result["status"] == ExecutionStatus.TIMEOUT
    assert elapsed < 10


def test_plain_timeout_and_success_unchanged(tmp_path):
    executor = LanguageExecutor(workspace_dir=str(tmp_path))

    slow = asyncio.run(executor.execute_code("echo begin; sleep 20", "bash", timeout=1))
    assert slow["status"] == ExecutionStatus.TIMEOUT
    assert slow["stdout"] == "begin\n"
    assert slow["execution_time"] < 10

    fast = asyncio.run(executor.execute_code("echo hi", "bash", timeout=10))
    assert fast["status"] == ExecutionStatus.SUCCESS
    assert fast["stdout"] == "hi\n"
