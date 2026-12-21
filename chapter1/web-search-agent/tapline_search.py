"""通过 Tapline 的 Brave Search 接口执行应用端的 web_search 工具。"""

import os
from typing import Any

import requests

SEARCH_URL = "https://api.tapline.sh/v1/brave-search/search"
API_KEY_ENV = "TAPLINE_API_KEY"
USER_AGENT = "ai-agent-book-web-search"
NUM_RESULTS = 5
TAPLINE_SEARCH_TOOL = {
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
    """把模型给出的关键词交给 Tapline，返回与 Parallel 路线同样结构的资料。"""
    query = arguments.get("query") if isinstance(arguments, dict) else None
    if not isinstance(query, str) or not query.strip():
        return {"error": "web_search 需要非空的 query 字符串"}
    key = api_key()
    if not key:
        raise RuntimeError(f"Tapline 搜索需要 {API_KEY_ENV}")
    try:
        response = requests.get(
            SEARCH_URL,
            headers={"X-API-Key": key, "User-Agent": USER_AGENT},
            params={"query": query.strip()},
            timeout=timeout,
            # 不跟随重定向，避免把 Key 和搜索词转发到别的主机。
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"Tapline 请求失败: {exc}") from exc
    if response.status_code != 200:
        try:
            message = response.json()["message"]
        except (ValueError, KeyError, TypeError):
            message = response.text[:200]
        raise RuntimeError(f"Tapline 返回 HTTP {response.status_code}: {message}")
    try:
        sources = response.json()["results"]
    except (ValueError, KeyError, TypeError) as exc:
        raise RuntimeError("Tapline 未返回可用的搜索结果") from exc
    if not isinstance(sources, list):
        raise RuntimeError("Tapline 未返回可用的搜索结果")
    results = [
        {
            "title": item.get("title") or "",
            "url": item["url"],
            "excerpts": [item["description"]] if item.get("description") else [],
        }
        for item in sources
        if isinstance(item, dict) and isinstance(item.get("url"), str)
    ]
    return {"results": results[:NUM_RESULTS]}
