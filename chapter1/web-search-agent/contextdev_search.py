"""通过 Context.dev 检索网页，并把与问题相关的段落交给模型。"""

import os
from typing import Any

import requests

SEARCH_URL = "https://api.context.dev/v1/search"
API_KEY_ENV = "CONTEXT_DEV_API_KEY"
NUM_RESULTS = 5
CONTEXTDEV_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "联网搜索并返回标题、链接和相关段落，缺少段落时返回网页摘要。",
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
    query = arguments.get("query") if isinstance(arguments, dict) else None
    if not isinstance(query, str) or not query.strip():
        return {"error": "web_search 需要非空的 query 字符串"}
    key = api_key()
    if not key:
        raise RuntimeError(f"Context.dev 搜索需要 {API_KEY_ENV}")
    try:
        with requests.Session() as session:
            # 不允许本地 .netrc 覆盖显式提供的 Bearer 凭据。
            session.trust_env = False
            response = session.post(
                SEARCH_URL,
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "query": query.strip(),
                    "index": {"id": "web", "highlights": {"maxCharacters": 600}},
                    "limit": NUM_RESULTS,
                },
                timeout=timeout,
                allow_redirects=False,
            )
    except (requests.RequestException, UnicodeError) as exc:
        # 异常文本或响应体可能包含请求头或搜索词，不写入轨迹。
        raise RuntimeError(f"Context.dev 请求失败: {type(exc).__name__}") from None
    if response.status_code != 200:
        raise RuntimeError(f"Context.dev 返回 HTTP {response.status_code}")
    try:
        data = response.json()
    except ValueError:
        data = None
    if not isinstance(data, dict) or not isinstance(data.get("results"), list):
        raise RuntimeError("Context.dev 未返回可用的搜索结果")

    results = []
    for item in data["results"]:
        if not isinstance(item, dict):
            continue
        url = item.get("url")
        if not isinstance(url, str) or not url.startswith(("https://", "http://")):
            continue
        passages = item.get("highlights")
        excerpts = []
        if isinstance(passages, list):
            excerpts = [p for p in passages if isinstance(p, str) and p.strip()]
        if (
            not excerpts
            and isinstance(item.get("description"), str)
            and item["description"].strip()
        ):
            excerpts = [item["description"]]
        title = item.get("title")
        results.append(
            {
                "title": title if isinstance(title, str) else "",
                "url": url,
                "excerpts": excerpts,
            }
        )
        if len(results) == NUM_RESULTS:
            break
    return {"results": results}
