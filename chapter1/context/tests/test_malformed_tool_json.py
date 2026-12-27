"""Regression: malformed tool-argument JSON must not abort the ReAct loop."""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from agent import HIDDEN_RESULT_MARKER, ContextAwareAgent, ContextMode


def _choice(*, content=None, tool_calls=None):
    msg = SimpleNamespace(
        content=content,
        tool_calls=tool_calls,
        reasoning_content=None,
        model_dump=lambda: {
            "role": "assistant",
            "content": content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in (tool_calls or [])
            ],
        },
    )
    return SimpleNamespace(message=msg)


@pytest.mark.parametrize(
    "mode, hidden_content",
    [
        (ContextMode.FULL, ""),
        (ContextMode.NO_TOOL_RESULTS, ""),
        (ContextMode.NO_TOOL_RESULTS, HIDDEN_RESULT_MARKER),
    ],
)
def test_execute_task_survives_malformed_tool_arguments_json(mode, hidden_content):
    agent = ContextAwareAgent(
        "test-key", mode, verbose=False, hidden_result_content=hidden_content
    )
    bad_call = SimpleNamespace(
        id="call-bad",
        function=SimpleNamespace(
            name="calculate",
            arguments='{"expression": "1+1",}',  # trailing comma
        ),
    )
    tool_turn = SimpleNamespace(choices=[_choice(tool_calls=[bad_call])])
    final_turn = SimpleNamespace(
        choices=[_choice(content="FINAL ANSWER: recovered")]
    )
    agent.client = MagicMock()
    agent.client.chat.completions.create = MagicMock(
        side_effect=[tool_turn, final_turn]
    )

    result = agent.execute_task("compute", max_iterations=5)

    assert result.get("error") is None
    assert result["completed"] is True
    assert result["task_success"] is None
    assert result["success"] is True  # backwards-compatible completion alias
    assert "recovered" in (result.get("final_answer") or result.get("answer") or "")
    trajectory = result["trajectory"]
    assert "Invalid tool arguments" in trajectory.tool_calls[0].result["error"]
    messages = trajectory.api_turns[1]["request"]["messages"]
    (reply,) = [m for m in messages if m["role"] == "tool"]
    assert reply["tool_call_id"] == bad_call.id
    if mode == ContextMode.NO_TOOL_RESULTS:
        assert reply["content"] == hidden_content
    else:
        assert "Invalid tool arguments" in reply["content"]
    assert agent.client.chat.completions.create.call_count == 2


def test_execute_task_does_not_complete_on_empty_terminal_content():
    agent = ContextAwareAgent("test-key", ContextMode.NO_TOOL_CALLS, verbose=False)
    empty_turn = SimpleNamespace(choices=[_choice(content="")])
    agent.client = MagicMock()
    agent.client.chat.completions.create = MagicMock(return_value=empty_turn)

    result = agent.execute_task("say something", max_iterations=5)

    assert result["final_answer"] is None
    assert result["completed"] is False
    assert result["task_success"] is None
    assert result["success"] is False
