"""通过 WebRouter 执行应用端的 web_search 工具（无需 API Key）。"""

import threading
from typing import Any

NUM_RESULTS = 5
INSTALL_HINT = "WebRouter 搜索需要先安装：pip install webrouter（Python 3.11+）"
WEBROUTER_SEARCH_TOOL = {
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

_router = None
_router_lock = threading.Lock()


def available() -> bool:
    try:
        import web_router  # noqa: F401
    except ImportError:
        return False
    return True


def _get_router():
    global _router
    with _router_lock:
        if _router is None:
            from web_router import WebRouter

            # 不读取环境变量里的任何服务商 Key，只走免 Key 的搜索链路，不会产生费用。
            _router = WebRouter(use_environment=False)
        return _router


def search_impl(arguments: dict[str, Any], *, timeout: float) -> dict[str, Any]:
    """把模型给出的关键词交给 WebRouter，返回与 Parallel 路线同样结构的资料。"""
    query = arguments.get("query") if isinstance(arguments, dict) else None
    if not isinstance(query, str) or not query.strip():
        return {"error": "web_search 需要非空的 query 字符串"}
    try:
        router = _get_router()
    except ImportError as exc:
        raise RuntimeError(INSTALL_HINT) from exc
    try:
        # timeout 是整次搜索（含自动切换服务商）的总时限。
        response = router.search(
            query.strip(), max_results=NUM_RESULTS, timeout=timeout, data_apis=False
        )
    except Exception as exc:
        raise RuntimeError(f"WebRouter 搜索失败: {exc}") from exc
    results = []
    for item in response.results:
        if not isinstance(item.url, str) or not item.url:
            continue
        excerpt = item.description or (getattr(item, "content", None) or "")[:500]
        results.append(
            {
                "title": item.title or "",
                "url": item.url,
                "excerpts": [excerpt] if excerpt else [],
            }
        )
    return {"results": results}
