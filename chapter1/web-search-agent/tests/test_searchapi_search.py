"""Offline tests for the SearchApi search route."""

import json
from unittest.mock import Mock

import httpx
import pytest
import requests
from openai import OpenAI

import main as cli
import searchapi_search
from agent import WebSearchAgent
from config import Config


def _response(status, payload):
    response = Mock(status_code=status, text=json.dumps(payload))
    response.json.return_value = payload
    return response


def test_search_sends_bearer_key_and_keeps_the_parallel_result_shape(monkeypatch):
    monkeypatch.setenv("SEARCHAPI_API_KEY", "sa-test")
    goto = "https://www.google.com/goto?url=CAESopaque-token"
    get = Mock(
        return_value=_response(
            200,
            {
                "organic_results": [
                    {
                        "position": 1,
                        "title": "What's New In Python 3.13",
                        "link": "https://docs.python.org/3/whatsnew/3.13.html",
                        "snippet": "CPython now has experimental support for free threading.",
                    },
                    {
                        "position": 2,
                        "title": "redirected result",
                        "link": goto,
                        "link_token": "opaque",
                        "domain": "github.com",
                        "snippet": "A lower-ranked result.",
                    },
                    {"title": "no snippet", "link": "https://example.org"},
                    {"title": "no link"},
                ]
            },
        )
    )
    monkeypatch.setattr(searchapi_search.requests, "get", get)

    data = searchapi_search.search_impl(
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
            {
                "title": "redirected result",
                "url": goto,
                "excerpts": ["A lower-ranked result."],
            },
            {"title": "no snippet", "url": "https://example.org", "excerpts": []},
        ]
    }
    (url,), kwargs = get.call_args
    assert url == "https://www.searchapi.io/api/v1/search"
    assert kwargs["headers"] == {
        "Authorization": "Bearer sa-test",
        "User-Agent": "searchapi-integration/bojieli-ai-agent-book",
    }
    assert kwargs["params"] == {
        "engine": "google",
        "q": "Python 3.13 free threading",
        "num": 5,
    }
    assert kwargs["timeout"] == 7
    assert kwargs["allow_redirects"] is False


def test_search_keeps_at_most_five_results(monkeypatch):
    monkeypatch.setenv("SEARCHAPI_API_KEY", "sa-test")
    payload = {
        "organic_results": [
            {"title": f"r{i}", "link": f"https://example.org/{i}"} for i in range(8)
        ]
    }
    monkeypatch.setattr(
        searchapi_search.requests, "get", Mock(return_value=_response(200, payload))
    )

    data = searchapi_search.search_impl({"query": "q"}, timeout=1)

    assert [item["title"] for item in data["results"]] == [f"r{i}" for i in range(5)]


def test_search_treats_googles_no_results_answer_as_empty(monkeypatch):
    monkeypatch.setenv("SEARCHAPI_API_KEY", "sa-test")
    payload = {"error": "Google didn't return any results."}
    monkeypatch.setattr(
        searchapi_search.requests, "get", Mock(return_value=_response(200, payload))
    )

    assert searchapi_search.search_impl({"query": "q"}, timeout=1) == {"results": []}


@pytest.mark.parametrize(
    ("status", "payload", "message"),
    [
        (401, {"error": "Invalid API key."}, "HTTP 401: Invalid API key."),
        (429, {"detail": "slow down"}, "HTTP 429"),
        (200, {"error": "Something else went wrong."}, "Something else went wrong."),
        (200, ["unexpected"], "未返回可用的搜索结果"),
        (200, {"organic_results": "not a list"}, "未返回可用的搜索结果"),
    ],
)
def test_search_reports_api_failures(status, payload, message, monkeypatch):
    monkeypatch.setenv("SEARCHAPI_API_KEY", "sa-test")
    monkeypatch.setattr(
        searchapi_search.requests,
        "get",
        Mock(return_value=_response(status, payload)),
    )

    with pytest.raises(RuntimeError, match=message):
        searchapi_search.search_impl({"query": "q"}, timeout=1)


def test_search_reports_a_non_json_error_body(monkeypatch):
    monkeypatch.setenv("SEARCHAPI_API_KEY", "sa-test")
    response = Mock(status_code=502, text="<html>Bad Gateway</html>")
    response.json.side_effect = ValueError("not json")
    monkeypatch.setattr(searchapi_search.requests, "get", Mock(return_value=response))

    with pytest.raises(RuntimeError, match="HTTP 502: <html>Bad Gateway"):
        searchapi_search.search_impl({"query": "q"}, timeout=1)


def test_search_wraps_transport_errors(monkeypatch):
    monkeypatch.setenv("SEARCHAPI_API_KEY", "sa-test")
    monkeypatch.setattr(
        searchapi_search.requests,
        "get",
        Mock(side_effect=requests.ConnectionError("refused")),
    )

    with pytest.raises(RuntimeError, match="SearchApi 请求失败"):
        searchapi_search.search_impl({"query": "q"}, timeout=1)


def test_search_without_key_or_query_sends_nothing(monkeypatch):
    get = Mock()
    monkeypatch.setattr(searchapi_search.requests, "get", get)

    assert "error" in searchapi_search.search_impl({"query": " "}, timeout=1)
    with pytest.raises(RuntimeError, match="SEARCHAPI_API_KEY"):
        searchapi_search.search_impl({"query": "q"}, timeout=1)
    get.assert_not_called()


def test_agent_refuses_searchapi_without_a_key():
    with pytest.raises(ValueError, match="SEARCHAPI_API_KEY"):
        WebSearchAgent(api_key="model-key", search_provider="searchapi")


@pytest.mark.parametrize("key_env", ["MOONSHOT_API_KEY", "OPENROUTER_API_KEY"])
def test_searchapi_cli_passes_search_evidence_to_the_model(
    key_env, monkeypatch, tmp_path
):
    monkeypatch.setattr(
        Config, "MOONSHOT_API_KEY", "test-key" if key_env == "MOONSHOT_API_KEY" else ""
    )
    monkeypatch.setenv(key_env, "test-key")
    monkeypatch.setenv("SEARCHAPI_API_KEY", "sa-test")
    url = "https://docs.python.org/3/whatsnew/3.13.html"
    query = "Python 3.13 free threading"
    results = {
        "results": [{"title": "3.13", "url": url, "excerpts": ["free-threaded"]}]
    }
    search = Mock(return_value=results)
    monkeypatch.setattr("agent.searchapi_search.search_impl", search)
    parallel = Mock()
    monkeypatch.setattr("agent.search_impl", parallel)
    specstream = Mock()
    monkeypatch.setattr("agent.specstream_search.search_impl", specstream)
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
                "searchapi",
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
    specstream.assert_not_called()
    formula_declaration.assert_not_called()
    saved = json.loads(output.read_text(encoding="utf-8"))
    assert saved["search_provider"] == "searchapi"
    assert saved["answer"] == f"free-threaded {url}"
