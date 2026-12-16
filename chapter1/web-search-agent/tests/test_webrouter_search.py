"""Offline tests for the keyless WebRouter search route."""

import json
import sys
import types
from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest
from openai import OpenAI

import main as cli
import webrouter_search
from agent import WebSearchAgent
from config import Config


@pytest.fixture(autouse=True)
def fresh_router(monkeypatch):
    monkeypatch.setattr(webrouter_search, "_router", None)


@pytest.fixture
def fake_web_router(monkeypatch):
    """Install a stand-in ``web_router`` module that records how it is built."""
    created = []

    class FakeWebRouter:
        def __init__(self, **kwargs):
            created.append(kwargs)
            self.search = Mock()

    module = types.ModuleType("web_router")
    module.WebRouter = FakeWebRouter
    monkeypatch.setitem(sys.modules, "web_router", module)
    return created


def _result(title, url, description="", content=None):
    return SimpleNamespace(title=title, url=url, description=description, content=content)


def test_router_reads_no_provider_keys_and_is_built_once(fake_web_router):
    first = webrouter_search._get_router()
    second = webrouter_search._get_router()

    assert first is second
    assert fake_web_router == [{"use_environment": False}]


def test_search_keeps_the_parallel_result_shape(fake_web_router):
    router = webrouter_search._get_router()
    router.search.return_value = SimpleNamespace(
        results=[
            _result(
                "What's New In Python 3.13",
                "https://docs.python.org/3/whatsnew/3.13.html",
                "CPython now has experimental support for free threading.",
            ),
            _result("no snippet", "https://example.org"),
            _result("page text only", "https://example.net", content="x" * 600),
            _result("no url", ""),
        ]
    )

    data = webrouter_search.search_impl(
        {"query": "  Python 3.13 free threading  "}, timeout=7
    )

    assert data == {
        "results": [
            {
                "title": "What's New In Python 3.13",
                "url": "https://docs.python.org/3/whatsnew/3.13.html",
                "excerpts": [
                    "CPython now has experimental support for free threading."
                ],
            },
            {"title": "no snippet", "url": "https://example.org", "excerpts": []},
            {
                "title": "page text only",
                "url": "https://example.net",
                "excerpts": ["x" * 500],
            },
        ]
    }
    router.search.assert_called_once_with(
        "Python 3.13 free threading", max_results=5, timeout=7, data_apis=False
    )


def test_search_wraps_router_errors(fake_web_router):
    webrouter_search._get_router().search.side_effect = RuntimeError("all down")

    with pytest.raises(RuntimeError, match="WebRouter 搜索失败: all down"):
        webrouter_search.search_impl({"query": "q"}, timeout=1)


def test_empty_query_builds_no_router(fake_web_router):
    assert "error" in webrouter_search.search_impl({"query": " "}, timeout=1)
    assert fake_web_router == []


def test_missing_package_gives_the_install_hint(monkeypatch):
    monkeypatch.setitem(sys.modules, "web_router", None)

    assert webrouter_search.available() is False
    with pytest.raises(RuntimeError, match="pip install webrouter"):
        webrouter_search.search_impl({"query": "q"}, timeout=1)
    with pytest.raises(ValueError, match="pip install webrouter"):
        WebSearchAgent(api_key="model-key", search_provider="webrouter")


@pytest.mark.parametrize("key_env", ["MOONSHOT_API_KEY", "OPENROUTER_API_KEY"])
def test_webrouter_cli_passes_search_evidence_to_the_model(
    key_env, fake_web_router, monkeypatch, tmp_path
):
    monkeypatch.setattr(
        Config, "MOONSHOT_API_KEY", "test-key" if key_env == "MOONSHOT_API_KEY" else ""
    )
    monkeypatch.setenv(key_env, "test-key")
    url = "https://docs.python.org/3/whatsnew/3.13.html"
    query = "Python 3.13 free threading"
    results = {
        "results": [{"title": "3.13", "url": url, "excerpts": ["free-threaded"]}]
    }
    search = Mock(return_value=results)
    monkeypatch.setattr("agent.webrouter_search.search_impl", search)
    parallel = Mock()
    monkeypatch.setattr("agent.search_impl", parallel)
    formula_declaration = Mock()
    monkeypatch.setattr("agent.requests.get", formula_declaration)

    model_requests = []

    def complete(request):
        payload = json.loads(request.content)
        model_requests.append(payload)
        if len(model_requests) == 1:
            assert [tool["function"]["name"] for tool in payload["tools"]] == [
                "web_search"
            ]
            message = {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "search",
                        "type": "function",
                        "function": {
                            "name": "web_search",
                            "arguments": json.dumps({"query": query}),
                        },
                    }
                ],
            }
            finish_reason = "tool_calls"
        else:
            evidence = payload["messages"][-1]
            assert evidence["tool_call_id"] == "search"
            assert json.loads(evidence["content"]) == results
            message = {"role": "assistant", "content": f"free-threaded {url}"}
            finish_reason = "stop"
        return httpx.Response(
            200,
            json={
                "id": "mock-chat",
                "object": "chat.completion",
                "created": 0,
                "model": payload["model"],
                "choices": [
                    {"index": 0, "finish_reason": finish_reason, "message": message}
                ],
            },
        )

    output = tmp_path / "search.json"
    with httpx.Client(transport=httpx.MockTransport(complete)) as http_client:
        monkeypatch.setattr(
            "agent.OpenAI", lambda **kwargs: OpenAI(http_client=http_client, **kwargs)
        )
        cli.main(
            [
                "What changed for threads in Python 3.13?",
                "--provider",
                "webrouter",
                "--quiet",
                "--output",
                str(output),
            ]
        )

    assert len(model_requests) == 2
    search.assert_called_once()
    assert search.call_args.args == ({"query": query},)
    assert search.call_args.kwargs["timeout"] > 0
    parallel.assert_not_called()
    formula_declaration.assert_not_called()
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert saved["search_provider"] == "webrouter"
    assert saved["answer"] == f"free-threaded {url}"
