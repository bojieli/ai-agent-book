"""Tests for the shared provider registry.

Focus is behaviour parity with the three per-chapter copies this module
replaces, plus the resolution rules that are easy to regress.
"""

import dataclasses

import httpx
import pytest
from openai import OpenAI

from agentbook.providers import (
    OPENROUTER_DEFAULT_MODEL,
    PROVIDERS,
    SUPPORTED_PROVIDERS,
    Provider,
    is_openrouter_key,
    map_model_to_openrouter,
    resolve_backend,
    resolve_llm_backend,
)
from agentbook.providers.registry import supported_providers
from agentbook.providers.resolution import build_openrouter_backend

PROVIDER_KEY_VARS = [
    "API_ROUTE_API_KEY",
    "API_ROUTE_BASE_URL",
    "RUNCRATE_API_KEY",
    "RUNCRATE_BASE_URL",
    "ATLASCLOUD_API_KEY",
    "ATLASCLOUD_BASE_URL",
    "OPPER_API_KEY",
    "OPPER_BASE_URL",
    "CHEAPERINFERENCE_API_KEY",
    "CHEAPERINFERENCE_BASE_URL",
    "DASHSCOPE_API_KEY",
    "DASHSCOPE_BASE_URL",
    "SILICONFLOW_API_KEY",
    "UBERLLM_API_KEY",
    "UBERLLM_BASE_URL",
    "WORLDROUTER_API_KEY",
    "WORLDROUTER_BASE_URL",
    "ONOMEO_API_KEY",
    "ONOMEO_BASE_URL",
    "TEAMOROUTER_API_KEY",
    "TEAMOROUTER_BASE_URL",
    "STRAITLY_API_KEY",
    "STRAITLY_BASE_URL",
    "LLMTR_API_KEY",
    "LLMTR_BASE_URL",
    "MORSE_API_KEY",
    "MORSE_BASE_URL",
    "IMPACT_RELAY_API_KEY",
    "IMPACT_RELAY_BASE_URL",
    "TOPXAI_API_KEY",
    "TOPXAI_BASE_URL",
    "LUNOMI_API_KEY",
    "LUNOMI_BASE_URL",
    "XINDU_API_KEY",
    "XINDU_BASE_URL",
    "ARK_API_KEY",
    "MOONSHOT_API_KEY",
    "KIMI_API_KEY",
    "DEEPSEEK_API_KEY",
    "KRILL_API_KEY",
    "ZHIPU_API_KEY",
    "OPENAI_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "OLLAMA_API_KEY",
    "OPENROUTER_API_KEY",
    "OPENROUTER_MODEL",
    "OPENROUTER_BASE_URL",
    "DEEPSEEK_BASE_URL",
    "KRILL_BASE_URL",
    "KIMI_BASE_URL",
    "OLLAMA_BASE_URL",
    "OPENAI_BASE_URL",
]


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    """Start every test from a known-empty environment."""
    for var in PROVIDER_KEY_VARS:
        monkeypatch.delenv(var, raising=False)


# --- model mapping ----------------------------------------------------------


@pytest.mark.parametrize(
    "model,expected",
    [
        ("openai/gpt-4o", "openai/gpt-4o"),  # already an OpenRouter id
        ("gpt-4o", "openai/gpt-4o"),
        ("o1-preview", "openai/o1-preview"),
        ("claude-sonnet-4", "anthropic/claude-sonnet-4.6"),
        ("claude-haiku-4", "anthropic/claude-haiku-4.5"),
        ("claude-opus-4", "anthropic/claude-opus-4.8"),
        ("kimi-k3", "moonshotai/kimi-k2.6"),
        # Regression: two of the three original copies dropped deepseek ids to
        # the catch-all default instead of mapping them.
        ("deepseek-v4-flash", "deepseek/deepseek-v4-flash"),
        ("qwen-2.5-72b-instruct", "qwen/qwen-2.5-72b-instruct"),
        ("qwen2.5-coder-32b", "qwen/qwen2.5-coder-32b"),
    ],
)
def test_map_model_to_openrouter(model, expected):
    assert map_model_to_openrouter(model) == expected


def test_unknown_model_falls_back_to_openrouter_model_env(monkeypatch):
    """Substituting a working default is opt-in, for callers that cannot send
    an unmapped id at all."""
    monkeypatch.setenv("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
    mapped = map_model_to_openrouter("doubao-seed-1-6", substitute_unknown=True)
    assert mapped == "google/gemma-4-31b-it:free"



def test_unknown_model_falls_back_to_default_when_openrouter_model_env_is_empty(monkeypatch):
    """Empty or whitespace OPENROUTER_MODEL must fall back to the package default.

    Locks out regression where OPENROUTER_MODEL set to empty string or whitespace
    bypassed OPENROUTER_DEFAULT_MODEL when substitute_unknown is True.
    """
    monkeypatch.setenv("OPENROUTER_MODEL", "   ")
    mapped = map_model_to_openrouter("doubao-seed-1-6", substitute_unknown=True)
    assert mapped == OPENROUTER_DEFAULT_MODEL

def test_unknown_model_is_returned_unchanged_by_default(monkeypatch):
    """The default keeps the reader's model id, so an unhosted one is rejected
    by name rather than silently answered by a different vendor's model."""
    monkeypatch.setenv("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
    assert map_model_to_openrouter("doubao-seed-1-6") == "doubao-seed-1-6"


# --- provider resolution ----------------------------------------------------


def test_direct_provider_key_is_used(monkeypatch):
    monkeypatch.setenv("MOONSHOT_API_KEY", "test-moonshot-key")
    backend = resolve_backend("kimi")
    assert backend.api_key == "test-moonshot-key"
    assert backend.base_url == "https://api.moonshot.cn/v1"
    assert backend.model == "kimi-k3"
    assert backend.using_openrouter is False


@pytest.mark.parametrize("suffix", ["/chat/completions", "/chat/completions/", "///"])
def test_sdk_appends_the_chat_path_once(monkeypatch, suffix):
    monkeypatch.setenv("KIMI_BASE_URL", "https://proxy.example/team/v1" + suffix)
    backend = resolve_backend("kimi", api_key="test-kimi-key")
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(200, json={"choices": []})

    with OpenAI(
        api_key=backend.api_key,
        base_url=backend.base_url,
        http_client=httpx.Client(transport=httpx.MockTransport(respond)),
    ) as client:
        client.chat.completions.create(
            model=backend.model, messages=[{"role": "user", "content": "hi"}]
        )

    assert [str(request.url) for request in requests] == [
        "https://proxy.example/team/v1/chat/completions"
    ]


def test_openrouter_override_is_the_same_for_direct_and_fallback_routes(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-router-key")
    base = "https://proxy.example/router/api/v1"
    monkeypatch.setenv("OPENROUTER_BASE_URL", base + "/chat/completions/")
    assert resolve_backend("openrouter").base_url == base
    assert resolve_backend("kimi").base_url == base


def test_base_url_keeps_nonterminal_paths_and_query_values(monkeypatch):
    url = "https://proxy.example/chat/completions/team?next=/chat/completions"
    monkeypatch.setenv("KIMI_BASE_URL", url)
    assert resolve_backend("kimi", api_key="test-kimi-key").base_url == url


def test_backend_repr_omits_the_api_key():
    backend = resolve_backend("kimi", api_key="test-kimi-key")
    assert backend.api_key not in repr(backend)
    assert backend.model in repr(backend)


def test_legacy_kimi_key_still_accepted(monkeypatch):
    monkeypatch.setenv("KIMI_API_KEY", "test-legacy-key")
    assert resolve_backend("kimi").api_key == "test-legacy-key"


def test_moonshot_alias_resolves_to_kimi(monkeypatch):
    monkeypatch.setenv("MOONSHOT_API_KEY", "test-moonshot-key")
    assert resolve_backend("moonshot").provider == "kimi"


def test_dashscope_key_uses_bailian_directly(monkeypatch):
    """A Bailian key must call Alibaba directly, not the SiliconFlow route."""
    monkeypatch.setenv("DASHSCOPE_API_KEY", "test-dashscope-key")
    backend = resolve_backend("dashscope")
    assert backend.api_key == "test-dashscope-key"
    assert backend.base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"
    assert backend.model == "qwen3.7-plus"
    assert backend.provider == "dashscope"
    assert backend.using_openrouter is False


@pytest.mark.parametrize("alias", ["qwen", "bailian"])
def test_qwen_and_bailian_aliases_resolve_to_dashscope(monkeypatch, alias):
    monkeypatch.setenv("DASHSCOPE_API_KEY", "test-dashscope-key")
    backend = resolve_backend(alias)
    assert backend.provider == "dashscope"
    assert backend.base_url == "https://dashscope.aliyuncs.com/compatible-mode/v1"


def test_dashscope_international_region_override(monkeypatch):
    monkeypatch.setenv("DASHSCOPE_API_KEY", "test-dashscope-key")
    monkeypatch.setenv(
        "DASHSCOPE_BASE_URL",
        "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
    )
    backend = resolve_backend("dashscope")
    assert backend.base_url == "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"


def test_krill_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("KRILL_API_KEY", "test-krill-key")
    backend = resolve_backend("krill")
    assert backend.api_key == "test-krill-key"
    assert backend.base_url == "https://api.krill-code.net/v1"
    assert backend.model == "gpt-5.6-luna"
    assert backend.provider == "krill"
    assert backend.using_openrouter is False


def test_krill_keeps_bare_model_ids(monkeypatch):
    monkeypatch.setenv("KRILL_API_KEY", "test-krill-key")
    backend = resolve_backend("krill", model="gemini-3.5-flash")
    assert backend.model == "gemini-3.5-flash"


def test_krill_base_url_override(monkeypatch):
    monkeypatch.setenv("KRILL_API_KEY", "test-krill-key")
    monkeypatch.setenv("KRILL_BASE_URL", "https://krill-gateway.example/v1")
    assert resolve_backend("krill").base_url == "https://krill-gateway.example/v1"


@pytest.mark.parametrize("provider", ["api_route", "api-route"])
@pytest.mark.parametrize("model", [None, "gpt-5.5", "deepseek-v4-flash"])
def test_explicit_api_route_keeps_its_endpoint_and_model(monkeypatch, provider, model):
    monkeypatch.setenv("API_ROUTE_API_KEY", "test-api-route-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    backend = resolve_backend(provider, model=model)
    assert backend.api_key == "test-api-route-key"
    assert backend.base_url == "https://global.api-route.com/v1"
    assert backend.model == (model or "deepseek-v4-flash")
    assert backend.provider == "api_route"
    assert backend.using_openrouter is False


def test_api_route_explicit_key_and_base_url_override(monkeypatch):
    monkeypatch.setenv("API_ROUTE_API_KEY", "test-env-key")
    monkeypatch.setenv("API_ROUTE_BASE_URL", "https://gateway.example/v1")
    backend = resolve_backend("api_route", api_key="test-explicit-key")
    assert backend.api_key == "test-explicit-key"
    assert backend.base_url == "https://gateway.example/v1"


def test_api_route_missing_key_names_its_credential():
    with pytest.raises(ValueError, match="API_ROUTE_API_KEY"):
        resolve_backend("api_route")


def test_atlascloud_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("ATLASCLOUD_API_KEY", "test-atlascloud-key")
    backend = resolve_backend("atlascloud")
    assert backend.api_key == "test-atlascloud-key"
    assert backend.base_url == "https://api.atlascloud.ai/v1"
    assert backend.model == "deepseek-ai/deepseek-v4-flash"
    assert backend.provider == "atlascloud"
    assert backend.using_openrouter is False


def test_atlascloud_namespaces_bare_model_ids(monkeypatch):
    monkeypatch.setenv("ATLASCLOUD_API_KEY", "test-atlascloud-key")
    assert resolve_backend("atlascloud", model="gpt-4o").model == "openai/gpt-4o"


def test_atlascloud_base_url_override(monkeypatch):
    monkeypatch.setenv("ATLASCLOUD_API_KEY", "test-atlascloud-key")
    monkeypatch.setenv("ATLASCLOUD_BASE_URL", "https://atlas.example/v1")
    assert resolve_backend("atlascloud").base_url == "https://atlas.example/v1"


def test_runcrate_key_uses_runcrate_endpoint_directly(monkeypatch):
    monkeypatch.setenv("RUNCRATE_API_KEY", "test-runcrate-key")
    backend = resolve_backend("runcrate")
    assert backend.api_key == "test-runcrate-key"
    assert backend.base_url == "https://api.runcrate.ai/v1"
    assert backend.model == "deepseek-ai/DeepSeek-V4.1-Flash"
    assert backend.provider == "runcrate"
    assert backend.using_openrouter is False


def test_runcrate_keeps_model_ids_unchanged(monkeypatch):
    monkeypatch.setenv("RUNCRATE_API_KEY", "test-runcrate-key")
    assert resolve_backend("runcrate", model="zai-org/GLM-5.3").model == "zai-org/GLM-5.3"


def test_runcrate_base_url_override(monkeypatch):
    monkeypatch.setenv("RUNCRATE_API_KEY", "test-runcrate-key")
    monkeypatch.setenv("RUNCRATE_BASE_URL", "https://runcrate.example/v1")
    assert resolve_backend("runcrate").base_url == "https://runcrate.example/v1"


def test_opper_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("OPPER_API_KEY", "test-opper-key")
    backend = resolve_backend("opper")
    assert backend.api_key == "test-opper-key"
    assert backend.base_url == "https://api.opper.ai/v3/compat"
    assert backend.model == "claude-sonnet-4-6"
    assert backend.provider == "opper"
    assert backend.using_openrouter is False


def test_opper_keeps_bare_model_ids(monkeypatch):
    monkeypatch.setenv("OPPER_API_KEY", "test-opper-key")
    backend = resolve_backend("opper", model="gemini-3.8-flash")
    assert backend.model == "gemini-3.8-flash"


def test_explicit_opper_keeps_gpt5_requests_on_its_endpoint(monkeypatch):
    monkeypatch.setenv("OPPER_API_KEY", "direct-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fallback-key")
    backend = resolve_backend("opper", model="gpt-5.4")
    assert backend.api_key == "direct-key"
    assert backend.provider == "opper"
    assert backend.model == "gpt-5.4"
    assert backend.using_openrouter is False


def test_opper_base_url_override(monkeypatch):
    monkeypatch.setenv("OPPER_API_KEY", "test-opper-key")
    monkeypatch.setenv("OPPER_BASE_URL", "https://opper.example/v3/compat")
    assert resolve_backend("opper").base_url == "https://opper.example/v3/compat"


def test_uberllm_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("UBERLLM_API_KEY", "test-uberllm-key")
    backend = resolve_backend("uberllm")
    assert backend.api_key == "test-uberllm-key"
    assert backend.base_url == "https://api.martllm.com/v1"
    assert backend.model == "deepseek/deepseek-v4-flash"
    assert backend.provider == "uberllm"
    assert backend.using_openrouter is False


def test_uberllm_namespaces_bare_model_ids(monkeypatch):
    monkeypatch.setenv("UBERLLM_API_KEY", "test-uberllm-key")
    assert resolve_backend("uberllm", model="gpt-4o").model == "openai/gpt-4o"


def test_explicit_uberllm_keeps_gpt5_requests_on_its_endpoint(monkeypatch):
    monkeypatch.setenv("UBERLLM_API_KEY", "direct-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fallback-key")
    backend = resolve_backend("uberllm", model="gpt-5.4")
    assert backend.api_key == "direct-key"
    assert backend.provider == "uberllm"
    assert backend.model == "openai/gpt-5.4"
    assert backend.using_openrouter is False


def test_uberllm_base_url_override(monkeypatch):
    monkeypatch.setenv("UBERLLM_API_KEY", "test-uberllm-key")
    monkeypatch.setenv("UBERLLM_BASE_URL", "https://uberllm.example/v1")
    assert resolve_backend("uberllm").base_url == "https://uberllm.example/v1"


def test_cheaperinference_key_uses_gateway_directly(monkeypatch):
    monkeypatch.setenv("CHEAPERINFERENCE_API_KEY", "test-cheaperinference-key")
    backend = resolve_backend("cheaperinference")
    assert backend.api_key == "test-cheaperinference-key"
    assert backend.base_url == "https://api.cheaperinference.com/v1"
    assert backend.model == "gpt-5.4-mini"
    assert backend.provider == "cheaperinference"
    assert backend.using_openrouter is False


def test_cheaperinference_keeps_bare_model_ids(monkeypatch):
    monkeypatch.setenv("CHEAPERINFERENCE_API_KEY", "test-cheaperinference-key")
    backend = resolve_backend("cheaperinference", model="claude-sonnet-5")
    assert backend.model == "claude-sonnet-5"


def test_cheaperinference_base_url_override(monkeypatch):
    monkeypatch.setenv("CHEAPERINFERENCE_API_KEY", "test-cheaperinference-key")
    monkeypatch.setenv("CHEAPERINFERENCE_BASE_URL", "https://ci-gateway.example/v1")
    assert resolve_backend("cheaperinference").base_url == "https://ci-gateway.example/v1"


def test_worldrouter_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("WORLDROUTER_API_KEY", "test-worldrouter-key")
    backend = resolve_backend("worldrouter")
    assert backend.api_key == "test-worldrouter-key"
    assert backend.base_url == "https://inference-api.worldrouter.ai/v1"
    assert backend.model == "deepseek-v4-flash"
    assert backend.provider == "worldrouter"
    assert backend.using_openrouter is False


def test_worldrouter_keeps_bare_model_ids(monkeypatch):
    monkeypatch.setenv("WORLDROUTER_API_KEY", "test-worldrouter-key")
    backend = resolve_backend("worldrouter", model="claude-sonnet-5-5")
    assert backend.model == "claude-sonnet-5-5"


def test_explicit_worldrouter_keeps_gpt5_requests_on_its_endpoint(monkeypatch):
    monkeypatch.setenv("WORLDROUTER_API_KEY", "direct-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fallback-key")
    backend = resolve_backend("worldrouter", model="gpt-5.4")
    assert backend.api_key == "direct-key"
    assert backend.provider == "worldrouter"
    assert backend.model == "gpt-5.4"
    assert backend.using_openrouter is False


def test_worldrouter_base_url_override(monkeypatch):
    monkeypatch.setenv("WORLDROUTER_API_KEY", "test-worldrouter-key")
    monkeypatch.setenv("WORLDROUTER_BASE_URL", "https://worldrouter.example/v1")
    assert resolve_backend("worldrouter").base_url == "https://worldrouter.example/v1"


def test_onomeo_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("ONOMEO_API_KEY", "test-onomeo-key")
    backend = resolve_backend("onomeo")
    assert backend.api_key == "test-onomeo-key"
    assert backend.base_url == "https://onomeo.com/v1"
    assert backend.model == "deepseek-v4.1-flash"
    assert backend.provider == "onomeo"
    assert backend.using_openrouter is False


def test_onomeo_keeps_bare_model_ids(monkeypatch):
    monkeypatch.setenv("ONOMEO_API_KEY", "test-onomeo-key")
    backend = resolve_backend("onomeo", model="claude-sonnet-5.5")
    assert backend.model == "claude-sonnet-5.5"


def test_explicit_onomeo_keeps_gpt5_requests_on_its_endpoint(monkeypatch):
    monkeypatch.setenv("ONOMEO_API_KEY", "direct-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fallback-key")
    backend = resolve_backend("onomeo", model="gpt-5.6-luna")
    assert backend.api_key == "direct-key"
    assert backend.provider == "onomeo"
    assert backend.model == "gpt-5.6-luna"
    assert backend.using_openrouter is False


def test_onomeo_base_url_override(monkeypatch):
    monkeypatch.setenv("ONOMEO_API_KEY", "test-onomeo-key")
    monkeypatch.setenv("ONOMEO_BASE_URL", "https://onomeo.example/v1")
    assert resolve_backend("onomeo").base_url == "https://onomeo.example/v1"


def test_teamorouter_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("TEAMOROUTER_API_KEY", "test-teamorouter-key")
    backend = resolve_backend("teamorouter")
    assert backend.api_key == "test-teamorouter-key"
    assert backend.base_url == "https://api.teamorouter.com/v1"
    assert backend.model == "deepseek-v4-flash"
    assert backend.provider == "teamorouter"
    assert backend.using_openrouter is False


def test_teamorouter_keeps_bare_model_ids(monkeypatch):
    monkeypatch.setenv("TEAMOROUTER_API_KEY", "test-teamorouter-key")
    backend = resolve_backend("teamorouter", model="claude-sonnet-5-5")
    assert backend.model == "claude-sonnet-5-5"


def test_explicit_teamorouter_keeps_gpt5_requests_on_its_endpoint(monkeypatch):
    monkeypatch.setenv("TEAMOROUTER_API_KEY", "direct-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fallback-key")
    backend = resolve_backend("teamorouter", model="gpt-5.6-luna")
    assert backend.api_key == "direct-key"
    assert backend.provider == "teamorouter"
    assert backend.model == "gpt-5.6-luna"
    assert backend.using_openrouter is False


def test_teamorouter_base_url_override(monkeypatch):
    monkeypatch.setenv("TEAMOROUTER_API_KEY", "test-teamorouter-key")
    monkeypatch.setenv("TEAMOROUTER_BASE_URL", "https://teamorouter.example/v1")
    assert resolve_backend("teamorouter").base_url == "https://teamorouter.example/v1"


def test_straitly_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("STRAITLY_API_KEY", "test-straitly-key")
    backend = resolve_backend("straitly")
    assert backend.api_key == "test-straitly-key"
    assert backend.base_url == "https://api.straitly.ai/v1"
    assert backend.model == "deepseek/deepseek-v4-1-flash-1017"
    assert backend.provider == "straitly"
    assert backend.using_openrouter is False


def test_straitly_keeps_bare_model_ids(monkeypatch):
    monkeypatch.setenv("STRAITLY_API_KEY", "test-straitly-key")
    backend = resolve_backend("straitly", model="claude-sonnet-5-5")
    assert backend.model == "claude-sonnet-5-5"


def test_explicit_straitly_keeps_gpt5_requests_on_its_endpoint(monkeypatch):
    monkeypatch.setenv("STRAITLY_API_KEY", "direct-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fallback-key")
    backend = resolve_backend("straitly", model="gpt-5.6-luna")
    assert backend.api_key == "direct-key"
    assert backend.provider == "straitly"
    assert backend.model == "gpt-5.6-luna"
    assert backend.using_openrouter is False


def test_straitly_base_url_override(monkeypatch):
    monkeypatch.setenv("STRAITLY_API_KEY", "test-straitly-key")
    monkeypatch.setenv("STRAITLY_BASE_URL", "https://straitly.example/v1")
    assert resolve_backend("straitly").base_url == "https://straitly.example/v1"


def test_llmtr_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("LLMTR_API_KEY", "test-llmtr-key")
    backend = resolve_backend("llmtr")
    assert backend.api_key == "test-llmtr-key"
    assert backend.base_url == "https://llmtr.com/v1"
    assert backend.model == "qwen/qwen3.8-flash"
    assert backend.provider == "llmtr"
    assert backend.using_openrouter is False


def test_llmtr_keeps_bare_model_ids(monkeypatch):
    monkeypatch.setenv("LLMTR_API_KEY", "test-llmtr-key")
    backend = resolve_backend("llmtr", model="claude-sonnet-5-5")
    assert backend.model == "claude-sonnet-5-5"


def test_explicit_llmtr_keeps_gpt5_requests_on_its_endpoint(monkeypatch):
    monkeypatch.setenv("LLMTR_API_KEY", "direct-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fallback-key")
    backend = resolve_backend("llmtr", model="gpt-5.6-luna")
    assert backend.api_key == "direct-key"
    assert backend.provider == "llmtr"
    assert backend.model == "gpt-5.6-luna"
    assert backend.using_openrouter is False


def test_llmtr_base_url_override(monkeypatch):
    monkeypatch.setenv("LLMTR_API_KEY", "test-llmtr-key")
    monkeypatch.setenv("LLMTR_BASE_URL", "https://llmtr.example/v1")
    assert resolve_backend("llmtr").base_url == "https://llmtr.example/v1"


def test_morse_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("MORSE_API_KEY", "test-morse-key")
    backend = resolve_backend("morse")
    assert backend.api_key == "test-morse-key"
    assert backend.base_url == "https://inference.trymorse.ai/v1"
    assert backend.model == "deepseek/deepseek-v4.1-flash"
    assert backend.provider == "morse"
    assert backend.using_openrouter is False


def test_morse_keeps_vendor_prefixed_model_ids(monkeypatch):
    monkeypatch.setenv("MORSE_API_KEY", "test-morse-key")
    backend = resolve_backend("morse", model="z-ai/glm-5.3")
    assert backend.model == "z-ai/glm-5.3"


def test_explicit_morse_keeps_gpt5_requests_on_its_endpoint(monkeypatch):
    monkeypatch.setenv("MORSE_API_KEY", "direct-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fallback-key")
    backend = resolve_backend("morse", model="gpt-5.6-luna")
    assert backend.api_key == "direct-key"
    assert backend.provider == "morse"
    assert backend.model == "gpt-5.6-luna"
    assert backend.using_openrouter is False


def test_morse_base_url_override(monkeypatch):
    monkeypatch.setenv("MORSE_API_KEY", "test-morse-key")
    monkeypatch.setenv("MORSE_BASE_URL", "https://morse.example/v1")
    assert resolve_backend("morse").base_url == "https://morse.example/v1"


def test_impact_relay_key_uses_multi_model_gateway_directly(monkeypatch):
    monkeypatch.setenv("IMPACT_RELAY_API_KEY", "test-impact-relay-key")
    backend = resolve_backend("impact_relay")
    assert backend.api_key == "test-impact-relay-key"
    assert backend.base_url == "https://api.impact-relay.com/v1"
    assert backend.model == "deepseek-v4.1-flash-free"
    assert backend.provider == "impact_relay"
    assert backend.using_openrouter is False


def test_impact_relay_keeps_bare_model_ids(monkeypatch):
    monkeypatch.setenv("IMPACT_RELAY_API_KEY", "test-impact-relay-key")
    backend = resolve_backend("impact_relay", model="claude-sonnet-5-5")
    assert backend.model == "claude-sonnet-5-5"


def test_explicit_impact_relay_keeps_gpt5_requests_on_its_endpoint(monkeypatch):
    monkeypatch.setenv("IMPACT_RELAY_API_KEY", "direct-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "fallback-key")
    backend = resolve_backend("impact_relay", model="gpt-5.6-luna")
    assert backend.api_key == "direct-key"
    assert backend.provider == "impact_relay"
    assert backend.model == "gpt-5.6-luna"
    assert backend.using_openrouter is False


def test_impact_relay_base_url_override(monkeypatch):
    monkeypatch.setenv("IMPACT_RELAY_API_KEY", "test-impact-relay-key")
    monkeypatch.setenv("IMPACT_RELAY_BASE_URL", "https://impact-relay.example/v1")
    assert resolve_backend("impact_relay").base_url == "https://impact-relay.example/v1"


def test_topxai_key_resolves_directly(monkeypatch):
    monkeypatch.setenv("TOPXAI_API_KEY", "test-topxai-key")
    backend = resolve_backend("topxai")
    assert backend.api_key == "test-topxai-key"
    assert backend.base_url == "https://api.topxai.xyz/v1"
    assert backend.model == "topx-pip"
    assert backend.provider == "topxai"
    assert backend.using_openrouter is False


def test_topxai_keeps_model_ids(monkeypatch):
    monkeypatch.setenv("TOPXAI_API_KEY", "test-topxai-key")
    assert resolve_backend("topxai", model="topx-orb").model == "topx-orb"


def test_topxai_base_url_override(monkeypatch):
    monkeypatch.setenv("TOPXAI_API_KEY", "test-topxai-key")
    monkeypatch.setenv("TOPXAI_BASE_URL", "https://topxai.example/v1")
    assert resolve_backend("topxai").base_url == "https://topxai.example/v1"


def test_lunomi_key_resolves_directly(monkeypatch):
    monkeypatch.setenv("LUNOMI_API_KEY", "test-lunomi-key")
    backend = resolve_backend("lunomi")
    assert backend.api_key == "test-lunomi-key"
    assert backend.base_url == "https://api.lunomi.io/v1"
    assert backend.model == "deepseek-v4.1-flash-uncensored"
    assert backend.provider == "lunomi"
    assert backend.using_openrouter is False


def test_lunomi_keeps_model_ids(monkeypatch):
    monkeypatch.setenv("LUNOMI_API_KEY", "test-lunomi-key")
    assert (
        resolve_backend("lunomi", model="qwen4-35b-a3b-uncensored-nothink").model
        == "qwen4-35b-a3b-uncensored-nothink"
    )


def test_lunomi_base_url_override(monkeypatch):
    monkeypatch.setenv("LUNOMI_API_KEY", "test-lunomi-key")
    monkeypatch.setenv("LUNOMI_BASE_URL", "https://lunomi.example/v1")
    assert resolve_backend("lunomi").base_url == "https://lunomi.example/v1"


def test_xindu_key_resolves_directly(monkeypatch):
    monkeypatch.setenv("XINDU_API_KEY", "test-xindu-key")
    backend = resolve_backend("xindu")
    assert backend.provider == "xindu"
    assert backend.api_key == "test-xindu-key"
    assert backend.base_url == "https://xindu.xyz/v1"
    assert backend.model == "gpt-6.3-astra"
    assert backend.using_openrouter is False


def test_explicit_xindu_keeps_gpt5_on_the_configured_endpoint(monkeypatch):
    monkeypatch.setenv("XINDU_API_KEY", "test-xindu-key")
    monkeypatch.setenv("XINDU_BASE_URL", "https://proxy.example/v1")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-router-key")
    backend = resolve_backend("xindu", model="gpt-5.4")
    assert backend.api_key == "test-xindu-key"
    assert backend.base_url == "https://proxy.example/v1"
    assert backend.model == "gpt-5.4"
    assert backend.using_openrouter is False


def test_missing_xindu_key_uses_only_the_universal_fallback(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    with pytest.raises(ValueError, match="XINDU_API_KEY"):
        resolve_backend("xindu")

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-router-key")
    backend = resolve_backend("xindu")
    assert backend.api_key == "test-router-key"
    assert backend.base_url == "https://openrouter.ai/api/v1"
    assert backend.using_openrouter is True


def test_explicit_cheaperinference_provider_is_not_hijacked_for_gpt5(monkeypatch):
    monkeypatch.setenv("CHEAPERINFERENCE_API_KEY", "test-cheaperinference-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    backend = resolve_backend("cheaperinference", model="gpt-5.4")
    assert backend.api_key == "test-cheaperinference-key"
    assert backend.base_url == "https://api.cheaperinference.com/v1"
    assert backend.model == "gpt-5.4"
    assert backend.using_openrouter is False


def test_default_cheaperinference_provider_is_rerouted_for_gpt5(monkeypatch):
    monkeypatch.setenv("CHEAPERINFERENCE_API_KEY", "test-cheaperinference-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    backend = resolve_backend("cheaperinference", model="gpt-5.4", chosen_by_reader=False)
    assert backend.api_key == "test-openrouter-key"
    assert backend.base_url == "https://openrouter.ai/api/v1"
    assert backend.model == "openai/gpt-5.4"
    assert backend.using_openrouter is True


def test_cheaperinference_still_falls_back_when_its_key_is_missing(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    backend = resolve_backend("cheaperinference")
    assert backend.api_key == "test-openrouter-key"
    assert backend.base_url == "https://openrouter.ai/api/v1"
    assert backend.model == "openai/gpt-5.4-mini"
    assert backend.using_openrouter is True


def test_explicit_krill_provider_is_not_hijacked_for_gpt5(monkeypatch):
    monkeypatch.setenv("KRILL_API_KEY", "test-krill-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    backend = resolve_backend("krill", model="gpt-5.6-luna")
    assert backend.api_key == "test-krill-key"
    assert backend.base_url == "https://api.krill-code.net/v1"
    assert backend.model == "gpt-5.6-luna"
    assert backend.using_openrouter is False


def test_default_krill_provider_is_rerouted_for_gpt5(monkeypatch):
    monkeypatch.setenv("KRILL_API_KEY", "test-krill-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    backend = resolve_backend(
        "krill", model="gpt-5.6-luna", chosen_by_reader=False
    )
    assert backend.api_key == "test-openrouter-key"
    assert backend.base_url == "https://openrouter.ai/api/v1"
    assert backend.model == "openai/gpt-5.6-luna"
    assert backend.using_openrouter is True


def test_krill_still_falls_back_when_its_key_is_missing(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    backend = resolve_backend("krill")
    assert backend.api_key == "test-openrouter-key"
    assert backend.base_url == "https://openrouter.ai/api/v1"
    assert backend.model == "openai/gpt-5.6-luna"
    assert backend.using_openrouter is True


def test_falls_back_to_openrouter_when_provider_key_missing(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key-1")
    backend = resolve_backend("kimi")
    assert backend.using_openrouter is True
    assert backend.base_url == "https://openrouter.ai/api/v1"
    assert backend.model == "moonshotai/kimi-k2.6"


def test_gpt5_prefers_openrouter_even_with_provider_key(monkeypatch):
    """gpt-5.x needs OpenAI org verification, so route it via OpenRouter."""
    monkeypatch.setenv("ARK_API_KEY", "test-ark-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key-2")
    backend = resolve_backend("doubao", model="gpt-5.6-luna")
    assert backend.using_openrouter is True
    assert backend.model == "openai/gpt-5.6-luna"


def test_explicit_openai_provider_is_not_hijacked_for_gpt5(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key-3")
    backend = resolve_backend("openai", model="gpt-5.6-luna")
    assert backend.using_openrouter is False
    assert backend.base_url == "https://api.openai.com/v1"


def test_default_openai_provider_is_rerouted_for_gpt5(monkeypatch):
    # An experiment that merely defaults to OpenAI is not the reader choosing
    # it: gpt-5.x on the direct chat completions endpoint refuses function
    # tools unless reasoning is off, so the reroute has to apply here.
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key-3b")
    backend = resolve_backend("openai", model="gpt-5.6-luna", chosen_by_reader=False)
    assert backend.using_openrouter is True
    assert backend.model == "openai/gpt-5.6-luna"


def test_default_openai_provider_stays_direct_without_openrouter_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    backend = resolve_backend("openai", model="gpt-5.6-luna", chosen_by_reader=False)
    assert backend.using_openrouter is False
    assert backend.base_url == "https://api.openai.com/v1"


def test_default_provider_flag_does_not_reroute_non_gpt5(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key-3c")
    backend = resolve_backend("openai", model="gpt-4o", chosen_by_reader=False)
    assert backend.using_openrouter is False
    assert backend.model == "gpt-4o"


def test_ollama_needs_no_key():
    backend = resolve_backend("ollama")
    assert backend.base_url == "http://localhost:11434/v1"
    assert backend.api_key  # non-empty placeholder for the OpenAI client
    assert backend.using_openrouter is False


def test_base_url_override(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://192.168.1.5:11434/v1")
    assert resolve_backend("ollama").base_url == "http://192.168.1.5:11434/v1"


def test_explicit_model_overrides_default(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key-4")
    backend = resolve_backend("openrouter", model="google/gemma-4-31b-it:free")
    assert backend.model == "google/gemma-4-31b-it:free"


def test_missing_key_error_names_the_variables():
    with pytest.raises(ValueError) as exc:
        resolve_backend("kimi")
    message = str(exc.value)
    assert "MOONSHOT_API_KEY" in message
    assert "OPENROUTER_API_KEY" in message
    assert "ollama" in message  # points at the zero-cost path


def test_unknown_provider_lists_supported_ones():
    with pytest.raises(ValueError) as exc:
        resolve_backend("not-a-provider")
    assert "Supported:" in str(exc.value)


def test_backend_unpacks_like_the_old_tuple(monkeypatch):
    monkeypatch.setenv("MOONSHOT_API_KEY", "test-moonshot-key")
    api_key, base_url, model, using_openrouter = resolve_backend("kimi")
    assert (api_key, model, using_openrouter) == ("test-moonshot-key", "kimi-k3", False)
    assert base_url.startswith("https://")


# --- backwards-compatible shim ---------------------------------------------


def test_shim_prefers_primary_key():
    assert resolve_llm_backend("test-primary-key", "https://example/v1", "kimi-k3") == (
        "test-primary-key",
        "https://example/v1",
        "kimi-k3",
        False,
    )


def test_shim_falls_back_to_openrouter(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key-5")
    key, base_url, model, using = resolve_llm_backend("", "https://example/v1", "kimi-k3")
    assert (key, using, model) == ("test-openrouter-key-5", True, "moonshotai/kimi-k2.6")
    assert base_url == "https://openrouter.ai/api/v1"


def test_shim_falls_back_to_openrouter_default_model_when_model_is_none(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key-6")
    key, base_url, model, using = resolve_llm_backend("", "https://example/v1", None)
    assert (key, using, model) == ("test-openrouter-key-6", True, OPENROUTER_DEFAULT_MODEL)
    assert base_url == "https://openrouter.ai/api/v1"

def test_shim_raises_without_any_key():
    with pytest.raises(ValueError, match="OPENROUTER_API_KEY"):
        resolve_llm_backend("", "https://example/v1", "kimi-k3")


# --- registry invariants ----------------------------------------------------


def test_every_provider_has_key_vars_unless_local():
    for name, spec in PROVIDERS.items():
        if spec.requires_key:
            assert spec.key_vars, f"{name} requires a key but declares no env var"


def test_supported_providers_covers_registry_and_aliases():
    """Chapter CLIs build --provider choices from this, so a new registry entry
    must be selectable without touching argparse."""
    for name in PROVIDERS:
        assert name in SUPPORTED_PROVIDERS
    for alias in ("moonshot", "ark", "google", "qwen", "bailian"):
        assert alias in SUPPORTED_PROVIDERS
    assert "dashscope" in SUPPORTED_PROVIDERS
    assert "ollama" in SUPPORTED_PROVIDERS
    assert "openai" in SUPPORTED_PROVIDERS
    assert "gemini" in SUPPORTED_PROVIDERS
    assert "krill" in SUPPORTED_PROVIDERS
    assert "atlascloud" in SUPPORTED_PROVIDERS
    assert "runcrate" in SUPPORTED_PROVIDERS
    assert "opper" in SUPPORTED_PROVIDERS
    assert "uberllm" in SUPPORTED_PROVIDERS
    assert "cheaperinference" in SUPPORTED_PROVIDERS
    assert "worldrouter" in SUPPORTED_PROVIDERS
    assert "onomeo" in SUPPORTED_PROVIDERS
    assert "teamorouter" in SUPPORTED_PROVIDERS
    assert "straitly" in SUPPORTED_PROVIDERS
    assert "llmtr" in SUPPORTED_PROVIDERS
    assert "morse" in SUPPORTED_PROVIDERS
    assert "impact_relay" in SUPPORTED_PROVIDERS
    assert "topxai" in SUPPORTED_PROVIDERS


def test_fallback_key_is_not_reusable_as_a_provider_key(monkeypatch):
    """A resolved fallback backend carries the OpenRouter key, not the
    provider's own. Callers that re-resolve must pass an empty key instead,
    or an OpenRouter key gets sent to the provider's endpoint."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-fallback-key")
    fallback = resolve_backend("gemini")
    assert fallback.using_openrouter is True
    assert fallback.api_key == "test-openrouter-fallback-key"

    # Re-resolving with that key would wrongly treat it as Gemini's own.
    wrong = resolve_backend("gemini", api_key=fallback.api_key)
    assert wrong.using_openrouter is False
    assert wrong.base_url.startswith("https://generativelanguage")

    # Passing an empty key keeps the fallback intact.
    right = resolve_backend("gemini", api_key="")
    assert right.using_openrouter is True
    assert right.base_url == "https://openrouter.ai/api/v1"


@pytest.mark.parametrize(
    "override,expected",
    [
        ("gpt-4o", "openai/gpt-4o"),
        ("claude-sonnet-4", "anthropic/claude-sonnet-4.6"),
        ("deepseek-v4-flash", "deepseek/deepseek-v4-flash"),
        # Vendors the chapter-local mappers knew and this one has to keep:
        # a Gemini id sent unmapped is rejected by OpenRouter, and the o-series
        # ships bare ids with no dash to anchor on.
        ("gemini-3.5-flash", "google/gemini-3.5-flash"),
        ("o3", "openai/o3"),
        ("o4-mini", "openai/o4-mini"),
        ("chatgpt-4o-latest", "openai/chatgpt-4o-latest"),
        # Already namespaced ids pass through untouched.
        ("google/gemma-4-26b-a4b-it:free", "google/gemma-4-26b-a4b-it:free"),
    ],
)
def test_direct_openrouter_maps_bare_model_ids(monkeypatch, override, expected):
    """Selecting openrouter directly still needs namespaced ids, so a bare
    override is mapped the same way as on the fallback path."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-direct-key")
    assert resolve_backend("openrouter", model=override).model == expected


def test_gemini_fallback_is_namespaced_for_openrouter(monkeypatch):
    """The reroute path maps too: an unmapped ``gemini-*`` id reaches OpenRouter
    under a name it does not host and is rejected."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-gemini-key")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    backend = resolve_backend("gemini", model="gemini-3.5-flash")
    assert backend.using_openrouter is True
    assert backend.model == "google/gemini-3.5-flash"


def test_keyless_provider_resolves_without_any_key():
    """Config.validate and similar callers must not treat a keyless provider
    as unconfigured -- ollama needs no key at all."""
    backend = resolve_backend("ollama")
    assert backend.provider == "ollama"
    assert PROVIDERS["ollama"].requires_key is False
    # No key set anywhere, yet resolution succeeds rather than raising.
    assert PROVIDERS["ollama"].api_key() == ""


def test_explicit_openrouter_key_wins_over_env_for_gpt5(monkeypatch):
    """An explicit key for the openrouter provider is an OpenRouter credential,
    so it must not be silently replaced by OPENROUTER_API_KEY."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-env-key")
    backend = resolve_backend("openrouter", model="gpt-5.6-luna", api_key="test-explicit-key")
    assert backend.using_openrouter is True
    assert backend.api_key == "test-explicit-key"


def test_explicit_openrouter_key_works_without_env(monkeypatch):
    backend = resolve_backend("openrouter", model="gpt-5.6-luna", api_key="test-only-key")
    assert backend.api_key == "test-only-key"
    assert backend.model == "openai/gpt-5.6-luna"


def test_other_providers_key_is_not_forwarded_to_openrouter(monkeypatch):
    """A doubao key is not an OpenRouter credential; the gpt-5 reroute must use
    the OpenRouter key, never the provider's own."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-env-key")
    backend = resolve_backend("doubao", model="gpt-5.6-luna", api_key="test-ark-explicit-key")
    assert backend.using_openrouter is True
    assert backend.api_key == "test-openrouter-env-key"


# --- extensibility: a registry-only edit must be sufficient -----------------
#
# registry.py promises that adding a provider means adding one entry and
# nothing else. These pin that promise for the cases that previously needed an
# edit to the resolver as well.


@pytest.fixture
def register_provider(monkeypatch):
    """Register a temporary provider, removed again after the test.

    Returns:
        A callable taking a name plus ``Provider`` field overrides, based on
        the ``openrouter`` entry.
    """

    def _register(name: str, **overrides) -> Provider:
        spec = dataclasses.replace(PROVIDERS["openrouter"], name=name, **overrides)
        monkeypatch.setitem(PROVIDERS, name, spec)
        return spec

    return _register


def test_second_aggregator_namespaces_models(register_provider):
    """A new aggregator must map bare model ids without touching resolution.py.

    Before ``namespaces_models`` existed this was gated on the literal provider
    name, so any other aggregator silently sent un-namespaced ids and 404'd at
    request time rather than failing in config.
    """
    register_provider(
        "together",
        base_url="https://api.together.xyz/v1",
        key_vars=("TOGETHER_API_KEY",),
        namespaces_models=True,
    )
    backend = resolve_backend("together", model="gpt-4o", api_key="test-together-key")
    assert backend.model == "openai/gpt-4o"
    # The explicit key belongs to that aggregator, so it must be honoured...
    assert backend.api_key == "test-together-key"
    # ...and sent to that aggregator. Sharing OpenRouter's id format must not
    # drag along OpenRouter's endpoint, or the credential goes to the wrong host.
    assert backend.base_url == "https://api.together.xyz/v1"
    assert backend.using_openrouter is False


def test_other_aggregator_key_is_not_treated_as_an_openrouter_key(register_provider):
    """A non-OpenRouter aggregator's key must not enable the gpt-5 reroute.

    ``namespaces_models`` describes id formatting, not credential
    compatibility: routing a Together key to OpenRouter fails authentication.
    """
    register_provider(
        "together",
        base_url="https://api.together.xyz/v1",
        key_vars=("TOGETHER_API_KEY",),
        namespaces_models=True,
    )
    backend = resolve_backend("together", model="gpt-5.6-luna", api_key="test-together-key")
    assert backend.using_openrouter is False
    assert backend.base_url == "https://api.together.xyz/v1"
    assert backend.api_key == "test-together-key"


def test_openrouter_still_routes_gpt5_with_an_explicit_key(monkeypatch):
    """The real OpenRouter provider keeps its explicit-key gpt-5 behaviour."""
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    backend = resolve_backend("openrouter", model="gpt-5.6-luna", api_key="test-openrouter-key")
    assert backend.using_openrouter is True
    assert backend.api_key == "test-openrouter-key"
    assert backend.model == "openai/gpt-5.6-luna"


def test_single_vendor_provider_does_not_namespace_models(register_provider):
    """The converse: a non-aggregator must receive the id it was given."""
    register_provider(
        "vendorx",
        base_url="https://api.vendorx.test/v1",
        key_vars=("VENDORX_API_KEY",),
        namespaces_models=False,
    )
    backend = resolve_backend("vendorx", model="gpt-4o", api_key="test-vendorx-key")
    assert backend.model == "gpt-4o"


def test_keyless_aggregator_still_gets_a_placeholder_key(register_provider):
    """Every backend needs a non-empty key: the OpenAI client rejects ``""``.

    The aggregator branch used to skip the placeholder fallback, so a keyless
    aggregator resolved to an empty credential.
    """
    register_provider("keyless_agg", requires_key=False, key_vars=(), namespaces_models=True)
    assert resolve_backend("keyless_agg", model="gpt-4o").api_key


def test_openrouter_backend_never_carries_an_empty_key():
    """The OpenRouter builder must apply the placeholder too.

    Covers ``build_openrouter_backend`` directly: the test above now reaches
    the plain-provider branch instead, so without this the builder's own
    fallback is unguarded -- deleting it breaks no test even though the path
    is reachable via a keyless provider that routes to OpenRouter.
    """
    assert build_openrouter_backend("gpt-4o", "").api_key
    assert build_openrouter_backend("gpt-4o", "test-real-key").api_key == "test-real-key"


def test_reroute_keeps_an_unmapped_model_id(monkeypatch):
    """Falling back for credential reasons must not change which model runs.

    A reader who named a native model and has only an OpenRouter key should see
    that model rejected, not silently answered by whatever OPENROUTER_MODEL
    happens to be -- the request would otherwise succeed against a different
    vendor entirely.
    """
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-env-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
    backend = resolve_backend("doubao", model="doubao-seed-1-6")
    assert backend.using_openrouter is True
    assert backend.model == "doubao-seed-1-6"


def test_aggregator_substitutes_an_unmapped_model_id(register_provider, monkeypatch):
    """The namespacing path keeps substituting: a bare unmapped id cannot be
    requested from an aggregator at all, so a working default beats a certain
    404."""
    monkeypatch.setenv("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
    register_provider(
        "together",
        base_url="https://api.together.xyz/v1",
        key_vars=("TOGETHER_API_KEY",),
        namespaces_models=True,
    )
    backend = resolve_backend("together", model="doubao-seed-1-6", api_key="test-together-key")
    assert backend.model == "google/gemma-4-31b-it:free"


@pytest.mark.parametrize(
    "api_key,expected",
    [
        ("sk-or-v1-abc", True),
        ("  sk-or-v1-abc  ", True),
        ("sk-proj-abc", False),
        ("test-moonshot-key", False),
        ("", False),
        (None, False),
    ],
)
def test_is_openrouter_key(api_key, expected):
    assert is_openrouter_key(api_key) is expected


def test_is_openrouter_key_does_not_influence_resolution(monkeypatch):
    """Attribution is for callers choosing a provider, not for the resolver.

    ``api_key`` means "this provider's credential"; honouring the prefix here
    would override the caller and contradict
    ``test_fallback_key_is_not_reusable_as_a_provider_key``.
    """
    backend = resolve_backend("kimi", model="kimi-k2.6", api_key="sk-or-v1-abc")
    assert backend.using_openrouter is False
    assert backend.base_url == "https://api.moonshot.cn/v1"


def test_supported_providers_helper_sees_late_registrations(register_provider):
    """``SUPPORTED_PROVIDERS`` is an import-time snapshot; the helper is live."""
    register_provider("latecomer", key_vars=("LATE_API_KEY",))
    assert "latecomer" not in SUPPORTED_PROVIDERS
    assert "latecomer" in supported_providers()


def test_placeholder_key_is_not_a_provider_name():
    """The placeholder credential must not be mistakable for an identity.

    It was once the string ``"ollama"``, making ``backend.api_key`` equal to
    ``backend.provider`` and indistinguishable from a real user-set key.
    """
    backend = resolve_backend("ollama")
    assert backend.api_key
    assert backend.api_key != backend.provider
    assert backend.api_key not in PROVIDERS


def test_openrouter_default_model_honours_openrouter_model_env(monkeypatch):
    """resolve_backend("openrouter") with no explicit model must use
    OPENROUTER_MODEL (the documented ':free' zero-cost selector), not the paid
    OPENROUTER_DEFAULT_MODEL."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
    backend = resolve_backend("openrouter")
    assert backend.using_openrouter is True
    assert backend.model == "google/gemma-4-31b-it:free"


def test_openrouter_explicit_model_still_wins_over_env(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-openrouter-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "google/gemma-4-31b-it:free")
    backend = resolve_backend("openrouter", model="gpt-4o")
    assert backend.model == "openai/gpt-4o"
