"""通过 Olostep Search API 执行应用端的 web_search 工具。"""

import os
from typing import Any

import requests

SEARCH_URL = "https://api.olostep.com/v1/searches"
API_KEY_ENV = "OLOSTEP_API_KEY"
NUM_RESULTS = 5
# Olostep 的摘录可能长达数千字，截短后再交给模型，避免几次搜索就占满上下文。
MAX_EXCERPT_CHARS = 2000
OLOSTEP_SEARCH_TOOL = {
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


def _excerpts(description: Any) -> list[str]:
    if not isinstance(description, str) or not description.strip():
        return []
    text = description.strip()
    if len(text) > MAX_EXCERPT_CHARS:
        text = text[: MAX_EXCERPT_CHARS - 1] + "…"
    return [text]


def search_impl(arguments: dict[str, Any], *, timeout: float) -> dict[str, Any]:
    """把模型给出的关键词交给 Olostep，返回与 Parallel 路线同样结构的资料。"""
    query = arguments.get("query") if isinstance(arguments, dict) else None
    if not isinstance(query, str) or not query.strip():
        return {"error": "web_search 需要非空的 query 字符串"}
    key = api_key()
    if not key:
        raise RuntimeError(f"Olostep 搜索需要 {API_KEY_ENV}")
    try:
        response = requests.post(
            SEARCH_URL,
            headers={"Authorization": f"Bearer {key}"},
            json={"query": query.strip(), "limit": NUM_RESULTS},
            timeout=timeout,
            # 不跟随重定向，避免把 Key 和搜索词转发到别的主机。
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"Olostep 请求失败: {exc}") from exc
    try:
        data = response.json()
    except ValueError:
        data = None
    if response.status_code != 200:
        error = data if isinstance(data, dict) else {}
        message = error.get("detail") or error.get("title") or response.text[:200]
        raise RuntimeError(f"Olostep 返回 HTTP {response.status_code}: {message}")
    result = data.get("result") if isinstance(data, dict) else None
    links = result.get("links") if isinstance(result, dict) else None
    if not isinstance(links, list):
        raise RuntimeError("Olostep 未返回可用的搜索结果")
    return {
        "results": [
            {
                "title": item.get("title") or "",
                "url": item["url"],
                "excerpts": _excerpts(item.get("description")),
            }
            for item in links
            if isinstance(item, dict) and isinstance(item.get("url"), str)
        ]
    }
