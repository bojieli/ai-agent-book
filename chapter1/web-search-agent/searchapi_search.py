"""通过 SearchApi（Google 搜索）执行应用端的 web_search 工具。"""

import os
from typing import Any

import requests

SEARCH_URL = "https://www.searchapi.io/api/v1/search"
API_KEY_ENV = "SEARCHAPI_API_KEY"
NUM_RESULTS = 5
USER_AGENT = "searchapi-integration/bojieli-ai-agent-book"
# Google 没有结果时，SearchApi 返回 HTTP 200，只带这条 error，没有 organic_results。
NO_RESULTS_ERROR = "Google didn't return any results."
SEARCHAPI_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "联网搜索并返回网页标题、链接和原文摘录。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "简短的搜索关键词"}
            },
            "required": ["query"],
        },
    },
}


def api_key() -> str:
    return os.environ.get(API_KEY_ENV, "").strip()


def search_impl(arguments: dict[str, Any], *, timeout: float) -> dict[str, Any]:
    """把模型给出的关键词交给 SearchApi，返回与 Parallel 路线同样结构的资料。"""
    query = arguments.get("query") if isinstance(arguments, dict) else None
    if not isinstance(query, str) or not query.strip():
        return {"error": "web_search 需要非空的 query 字符串"}
    key = api_key()
    if not key:
        raise RuntimeError(f"SearchApi 搜索需要 {API_KEY_ENV}")
    try:
        response = requests.get(
            SEARCH_URL,
            headers={"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT},
            params={"engine": "google", "q": query.strip(), "num": NUM_RESULTS},
            timeout=timeout,
            # 不跟随重定向，避免把 Key 和搜索词转发到别的主机。
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"SearchApi 请求失败: {exc}") from exc
    try:
        data = response.json()
    except ValueError:
        data = None
    error = data.get("error") if isinstance(data, dict) else None
    if response.status_code != 200:
        message = error if isinstance(error, str) else response.text[:200]
        raise RuntimeError(f"SearchApi 返回 HTTP {response.status_code}: {message}")
    if not isinstance(data, dict):
        raise RuntimeError("SearchApi 未返回可用的搜索结果")
    organic = data.get("organic_results")
    if organic is None:
        if error is None or error == NO_RESULTS_ERROR:
            return {"results": []}
        raise RuntimeError(f"SearchApi 搜索失败: {error}")
    if not isinstance(organic, list):
        raise RuntimeError("SearchApi 未返回可用的搜索结果")
    # 排名靠后的结果，Google 常给出 https://www.google.com/goto?url=… 跳转链接，
    # url 参数是不透明的令牌，不能解码出目标地址，这里原样保留。
    results = [
        {
            "title": item.get("title") or "",
            "url": item["link"],
            "excerpts": [item["snippet"]] if item.get("snippet") else [],
        }
        for item in organic
        if isinstance(item, dict) and isinstance(item.get("link"), str)
    ]
    return {"results": results[:NUM_RESULTS]}
