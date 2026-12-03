"""Child processes must not inherit the MCP stdio server's stdin (the JSON-RPC stream)."""
import asyncio
import os

import pytest
from config import Config
from execution_tools import ExecutionTools
from llm_helper import LLMHelper
from multilang_executor import LanguageExecutor

PROTOCOL_LINE = b'{"jsonrpc":"2.0","method":"notifications/cancelled"}\n'


@pytest.fixture
def protocol_on_stdin():
    """Put a pipe holding a JSON-RPC message on fd 0, as mcp.server.stdio has."""
    read_fd, write_fd = os.pipe()
    os.write(write_fd, PROTOCOL_LINE)
    os.close(write_fd)
    saved = os.dup(0)
    os.dup2(read_fd, 0)
    os.close(read_fd)
    try:
        yield
    finally:
        os.dup2(saved, 0)
        os.close(saved)


def test_code_interpreter_input_does_not_read_server_stdin(tmp_path, protocol_on_stdin):
    result = asyncio.run(
        LanguageExecutor(workspace_dir=str(tmp_path)).execute_code(
            "try:\n    print('read:', input())\nexcept EOFError:\n    print('eof')\n",
            "python",
            timeout=10,
        )
    )

    assert "jsonrpc" not in result["stdout"]
    assert "eof" in result["stdout"]


def test_explicit_stdin_still_reaches_the_child(tmp_path, protocol_on_stdin):
    result = asyncio.run(
        LanguageExecutor(workspace_dir=str(tmp_path)).execute_code(
            "print('read:', input())", "python", timeout=10, stdin="hello\n",
        )
    )

    assert "read: hello" in result["stdout"]


def test_virtual_terminal_does_not_read_server_stdin(tmp_path, monkeypatch, protocol_on_stdin):
    monkeypatch.setattr(Config, "WORKSPACE_DIR", str(tmp_path))

    result = asyncio.run(ExecutionTools(LLMHelper()).virtual_terminal(command="cat", timeout=10))

    assert result["success"]
    assert "jsonrpc" not in result["stdout"]
