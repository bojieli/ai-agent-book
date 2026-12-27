"""Offline tests for the Context.dev search route."""

import json
from unittest.mock import Mock

import httpx
import requests
from openai import OpenAI
import pytest

import contextdev_search
import main as cli
from agent import WebSearchAgent
from config import Config


def test_query_and_key_are_required_before_search(monkeypatch):
    post = Mock()
    monkeypatch.setattr(requests.Session, "post", post)
    monkeypatch.setenv("CONTEXT_DEV_API_KEY", "  ")
    with pytest.raises(ValueError, match="CONTEXT_DEV_API_KEY"):
        WebSearchAgent(api_key="model-test", search_provider="contextdev")
    with pytest.raises(RuntimeError, match="CONTEXT_DEV_API_KEY"):
        contextdev_search.search_impl({"query": "q"}, timeout=5)
    monkeypatch.setenv("CONTEXT_DEV_API_KEY", "test")
    for bad in (None, {}, {"query": 42}, {"query": "  "}):
        assert "error" in contextdev_search.search_impl(bad, timeout=5)
    post.assert_not_called()


def test_search_uses_passages_then_description_and_limits_results(monkeypatch):
    monkeypatch.setenv("CONTEXT_DEV_API_KEY", "  test  ")
    rows = [
        None,
        {"url": "javascript:void(0)"},
        {"title": "Missing link"},
        {"url": "https://example.org/a", "title": "A", "highlights": ["a", None, "b"]},
        {"url": "https://example.org/b", "highlights": [], "description": "summary"},
    ] + [{"url": f"https://example.org/{i}"} for i in range(6)]
    post = Mock(return_value=httpx.Response(200, json={"results": rows}))
    monkeypatch.setattr(requests.Session, "post", post)
    results = contextdev_search.search_impl({"query": "  example  "}, timeout=7)
    post.assert_called_once_with(
        "https://api.context.dev/v1/search",
        headers={"Authorization": "Bearer test"},
        json={
            "query": "example",
            "index": {"id": "web", "highlights": {"maxCharacters": 600}},
            "limit": 5,
        },
        timeout=7,
        allow_redirects=False,
    )
    assert results["results"] == [
        {"title": "A", "url": "https://example.org/a", "excerpts": ["a", "b"]},
        {"title": "", "url": "https://example.org/b", "excerpts": ["summary"]},
    ] + [
        {"title": "", "url": f"https://example.org/{i}", "excerpts": []}
        for i in range(3)
    ]
    post.return_value = httpx.Response(200, json={"results": []})
    assert contextdev_search.search_impl({"query": "q"}, timeout=5) == {"results": []}


@pytest.mark.parametrize(
    "result",
    [
        httpx.Response(307, headers={"Location": "https://example.org"}),
        httpx.Response(402, text="sensitive"),
        httpx.Response(429),
        httpx.Response(200, json={"results": {}}),
        httpx.Response(200, text="not JSON"),
        requests.Timeout("sensitive"),
    ],
)
def test_failure_never_retries_or_exposes_error_body(monkeypatch, result):
    monkeypatch.setenv("CONTEXT_DEV_API_KEY", "sensitive")
    post = Mock(side_effect=[result])
    monkeypatch.setattr(requests.Session, "post", post)
    with pytest.raises(RuntimeError, match="Context.dev") as error:
        contextdev_search.search_impl({"query": "q"}, timeout=2)
    assert "sensitive" not in str(error.value)
    post.assert_called_once()


@pytest.mark.parametrize("key_env", ["MOONSHOT_API_KEY", "OPENROUTER_API_KEY"])
def test_cli_delivers_evidence_only_on_a_tool_call(key_env, monkeypatch, tmp_path):
    monkeypatch.setenv(key_env, "model-test")
    monkeypatch.setattr(
        Config,
        "MOONSHOT_API_KEY",
        "model-test" if key_env == "MOONSHOT_API_KEY" else "",
    )
    monkeypatch.setenv("CONTEXT_DEV_API_KEY", "search-test")
    url = "https://docs.python.org/3/whatsnew/3.13.html"
    hit = {"url": url, "title": "Python 3.13", "highlights": ["Free threading"]}
    post = Mock(return_value=httpx.Response(200, json={"results": [hit]}))
    monkeypatch.setattr(requests.Session, "post", post)

    def complete(request):
        payload = json.loads(request.content)
        assert [t["function"]["name"] for t in payload["tools"]] == ["web_search"]
        assert "search-test" not in request.content.decode()
        last = payload["messages"][-1]
        if last["role"] == "user":
            post.assert_not_called()
            message = {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "search",
                        "type": "function",
                        "function": {
                            "name": "web_search",
                            "arguments": json.dumps({"query": "free threading"}),
                        },
                    }
                ],
            }
            finish = "tool_calls"
        else:
            assert last["role"] == "tool" and last["tool_call_id"] == "search"
            assert json.loads(last["content"])["results"][0]["excerpts"] == [
                "Free threading"
            ]
            message = {"role": "assistant", "content": f"Free threading {url}"}
            finish = "stop"
        return httpx.Response(
            200,
            json={
                "id": "mock-chat",
                "object": "chat.completion",
                "created": 0,
                "model": payload["model"],
                "choices": [{"index": 0, "finish_reason": finish, "message": message}],
            },
        )

    output = tmp_path / "answer.json"
    with httpx.Client(transport=httpx.MockTransport(complete)) as client:
        monkeypatch.setattr(
            "agent.OpenAI", lambda **kw: OpenAI(http_client=client, **kw)
        )
        cli.main(
            ["example", "--quiet", "--provider", "contextdev", "--output", str(output)]
        )
    post.assert_called_once()
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert saved["search_provider"] == "contextdev"
    assert saved["answer"] == f"Free threading {url}"
