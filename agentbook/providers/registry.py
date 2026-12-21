"""The provider registry: which backends exist and what they are called.

This module is pure data plus lookup. Adding a provider means adding one entry
to :data:`PROVIDERS` and nothing else -- chapter CLIs build their
``--provider`` choices from :data:`SUPPORTED_PROVIDERS`, so a new entry becomes
selectable without touching any argparse code.

Resolution *policy* -- which provider wins, when to fall back -- lives in
:mod:`agentbook.providers.resolution`, not here.
"""

from __future__ import annotations

from .models import Provider
from .openrouter import OPENROUTER_BASE_URL, OPENROUTER_DEFAULT_MODEL

__all__ = [
    "PROVIDERS",
    "SUPPORTED_PROVIDERS",
    "canonical_provider",
    "lookup",
    "supported_providers",
]

PROVIDERS: dict[str, Provider] = {
    "dashscope": Provider(
        name="dashscope",
        # Alibaba Cloud Model Studio (Bailian) keys are region-bound. Default
        # to the mainland endpoint for this Chinese-first project; readers
        # using an international-region key can set DASHSCOPE_BASE_URL to the
        # Singapore endpoint documented in the experiment README.
        base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
        default_model="qwen3.7-plus",
        key_vars=("DASHSCOPE_API_KEY",),
        base_url_var="DASHSCOPE_BASE_URL",
    ),
    "siliconflow": Provider(
        name="siliconflow",
        base_url="https://api.siliconflow.cn/v1",
        default_model="Qwen/Qwen3.5-397B-A17B",
        key_vars=("SILICONFLOW_API_KEY",),
    ),
    "doubao": Provider(
        name="doubao",
        base_url="https://ark.cn-beijing.volces.com/api/v3",
        default_model="doubao-seed-1-6-thinking-250715",
        key_vars=("ARK_API_KEY",),
    ),
    "kimi": Provider(
        name="kimi",
        base_url="https://api.moonshot.cn/v1",
        default_model="kimi-k3",
        # KIMI_API_KEY kept for backwards compatibility.
        key_vars=("MOONSHOT_API_KEY", "KIMI_API_KEY"),
        base_url_var="KIMI_BASE_URL",
    ),
    "deepseek": Provider(
        name="deepseek",
        base_url="https://api.deepseek.com",
        # V4 Flash is OpenAI-compatible with tool calling + thinking mode.
        # Legacy deepseek-chat / deepseek-reasoner aliases deprecated 2026-07-24.
        default_model="deepseek-v4-flash",
        key_vars=("DEEPSEEK_API_KEY",),
        base_url_var="DEEPSEEK_BASE_URL",
    ),
    "zhipu": Provider(
        name="zhipu",
        base_url="https://open.bigmodel.cn/api/paas/v4",
        default_model="glm-5.2",
        key_vars=("ZHIPU_API_KEY",),
    ),
    "krill": Provider(
        name="krill",
        base_url="https://api.krill-code.net/v1",
        default_model="gpt-5.6-luna",
        key_vars=("KRILL_API_KEY",),
        base_url_var="KRILL_BASE_URL",
    ),
    "api_route": Provider(
        name="api_route",
        base_url="https://global.api-route.com/v1",
        default_model="deepseek-v4-flash",
        key_vars=("API_ROUTE_API_KEY",),
        base_url_var="API_ROUTE_BASE_URL",
    ),
    "atlascloud": Provider(
        name="atlascloud",
        base_url="https://api.atlascloud.ai/v1",
        default_model="deepseek-ai/deepseek-v4-flash",
        key_vars=("ATLASCLOUD_API_KEY",),
        base_url_var="ATLASCLOUD_BASE_URL",
        # Atlas Cloud serves models from multiple vendors under namespaced ids.
        namespaces_models=True,
    ),
    "runcrate": Provider(
        name="runcrate",
        base_url="https://api.runcrate.ai/v1",
        default_model="deepseek-ai/DeepSeek-V4.1-Flash",
        key_vars=("RUNCRATE_API_KEY",),
        base_url_var="RUNCRATE_BASE_URL",
    ),
    "opper": Provider(
        name="opper",
        base_url="https://api.opper.ai/v3/compat",
        default_model="claude-sonnet-4-6",
        key_vars=("OPPER_API_KEY",),
        base_url_var="OPPER_BASE_URL",
        # Opper serves many vendors' models under bare ids such as
        # claude-sonnet-4-6, so ids are sent as given rather than namespaced.
    ),
    "uberllm": Provider(
        name="uberllm",
        base_url="https://api.martllm.com/v1",
        default_model="deepseek/deepseek-v4-flash",
        key_vars=("UBERLLM_API_KEY",),
        base_url_var="UBERLLM_BASE_URL",
        # MartLLM serves models from multiple vendors under namespaced ids.
        namespaces_models=True,
    ),
    "cheaperinference": Provider(
        name="cheaperinference",
        base_url="https://api.cheaperinference.com/v1",
        default_model="gpt-5.4-mini",
        key_vars=("CHEAPERINFERENCE_API_KEY",),
        base_url_var="CHEAPERINFERENCE_BASE_URL",
    ),
    "worldrouter": Provider(
        name="worldrouter",
        base_url="https://inference-api.worldrouter.ai/v1",
        default_model="deepseek-v4-flash",
        key_vars=("WORLDROUTER_API_KEY",),
        base_url_var="WORLDROUTER_BASE_URL",
        # WorldRouter serves many vendors' models under bare ids such as
        # claude-sonnet-5-5, so ids are sent as given rather than namespaced.
    ),
    "onomeo": Provider(
        name="onomeo",
        base_url="https://onomeo.com/v1",
        default_model="deepseek-v4.1-flash",
        key_vars=("ONOMEO_API_KEY",),
        base_url_var="ONOMEO_BASE_URL",
        # onomeo serves many vendors' models under bare ids such as
        # claude-sonnet-5.5, so ids are sent as given rather than namespaced.
    ),
    "teamorouter": Provider(
        name="teamorouter",
        base_url="https://api.teamorouter.com/v1",
        default_model="deepseek-v4-flash",
        key_vars=("TEAMOROUTER_API_KEY",),
        base_url_var="TEAMOROUTER_BASE_URL",
        # TeamoRouter serves many vendors' models under bare ids such as
        # claude-sonnet-5-5, so ids are sent as given rather than namespaced.
    ),
    "straitly": Provider(
        name="straitly",
        base_url="https://api.straitly.ai/v1",
        default_model="deepseek/deepseek-v4-1-flash-1017",
        key_vars=("STRAITLY_API_KEY",),
        base_url_var="STRAITLY_BASE_URL",
        # Straitly serves models under both bare ids (e.g. claude-sonnet-5-5)
        # and vendor-prefixed ids (e.g. deepseek/deepseek-v4-1-flash-1017), so
        # ids are sent as given rather than rewritten.
    ),
    "llmtr": Provider(
        name="llmtr",
        base_url="https://llmtr.com/v1",
        default_model="qwen/qwen3.8-flash",
        key_vars=("LLMTR_API_KEY",),
        base_url_var="LLMTR_BASE_URL",
        # LLMTR serves models under vendor-prefixed ids (e.g. qwen/qwen3.8-flash),
        # so ids are sent as given rather than rewritten.
    ),
    "requesty": Provider(
        name="requesty",
        base_url="https://router.requesty.ai/v1",
        default_model="openai/gpt-4o-mini",
        key_vars=("REQUESTY_API_KEY",),
        base_url_var="REQUESTY_BASE_URL",
        # Requesty serves models under vendor-prefixed ids (e.g. openai/gpt-4o-mini)
        # and bare managed ids (e.g. gpt-5.4), so ids are sent as given rather
        # than rewritten. REQUESTY_BASE_URL selects the EU endpoint
        # (https://router.eu.requesty.ai/v1).
    ),
    "morse": Provider(
        name="morse",
        base_url="https://inference.trymorse.ai/v1",
        default_model="deepseek/deepseek-v4.1-flash",
        key_vars=("MORSE_API_KEY",),
        base_url_var="MORSE_BASE_URL",
        # Morse serves open-weight models under vendor-prefixed ids (e.g.
        # deepseek/deepseek-v4.1-flash), so ids are sent as given rather than
        # rewritten.
    ),
    "impact_relay": Provider(
        name="impact_relay",
        base_url="https://api.impact-relay.com/v1",
        default_model="deepseek-v4.1-flash-free",
        key_vars=("IMPACT_RELAY_API_KEY",),
        base_url_var="IMPACT_RELAY_BASE_URL",
        # Impact Relay serves many vendors' models under bare ids such as
        # claude-sonnet-5-5, so ids are sent as given rather than namespaced.
    ),
    "topxai": Provider(
        name="topxai",
        base_url="https://api.topxai.xyz/v1",
        default_model="topx-pip",
        key_vars=("TOPXAI_API_KEY",),
        base_url_var="TOPXAI_BASE_URL",
        # TopxAI serves its own topx-* model ids, so ids are sent as given.
    ),
    "lunomi": Provider(
        name="lunomi",
        base_url="https://api.lunomi.io/v1",
        default_model="deepseek-v4.1-flash-uncensored",
        key_vars=("LUNOMI_API_KEY",),
        base_url_var="LUNOMI_BASE_URL",
        # Lunomi serves open-weight models under bare ids such as
        # deepseek-v4.1-flash-uncensored, so ids are sent as given.
    ),
    "openrouter": Provider(
        name="openrouter",
        base_url=OPENROUTER_BASE_URL,
        default_model=OPENROUTER_DEFAULT_MODEL,
        key_vars=("OPENROUTER_API_KEY",),
        base_url_var="OPENROUTER_BASE_URL",
        # Resells many vendors' models, so ids must be namespaced.
        namespaces_models=True,
    ),
    "openai": Provider(
        name="openai",
        base_url="https://api.openai.com/v1",
        default_model="gpt-4o",
        key_vars=("OPENAI_API_KEY",),
        base_url_var="OPENAI_BASE_URL",
    ),
    "gemini": Provider(
        name="gemini",
        # Google exposes an OpenAI-compatible endpoint; the free tier is
        # generous enough for most chapter experiments.
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        default_model="gemini-2.5-flash",
        key_vars=("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    ),
    "ollama": Provider(
        name="ollama",
        base_url="http://localhost:11434/v1",
        default_model="qwen3:8b",
        # Ollama ignores the key but the OpenAI client requires a non-empty one.
        key_vars=("OLLAMA_API_KEY",),
        base_url_var="OLLAMA_BASE_URL",
        requires_key=False,
    ),
}

# Provider names used interchangeably in the chapters, mapped to canonical ones.
_ALIASES = {
    "api-route": "api_route",
    "moonshot": "kimi",
    "ark": "doubao",
    "google": "gemini",
    # "Qwen" is the model family and "Bailian" is the product name; both
    # select Alibaba's DashScope-compatible endpoint rather than SiliconFlow.
    "qwen": "dashscope",
    "bailian": "dashscope",
}

# Every accepted name, canonical plus aliases. Chapter CLIs use this for their
# --provider choices so a new registry entry is immediately selectable instead
# of being rejected by argparse.
#
# Computed once at import: PROVIDERS is a module-level table edited in source,
# not registered at runtime. Anything mutating PROVIDERS after import (tests
# do, to exercise hypothetical providers) must read supported_providers()
# instead, which recomputes.
SUPPORTED_PROVIDERS: tuple[str, ...] = tuple(sorted(set(PROVIDERS) | set(_ALIASES)))


def supported_providers() -> tuple[str, ...]:
    """Return every accepted provider name, canonical plus aliases.

    Prefer the :data:`SUPPORTED_PROVIDERS` constant unless
    :data:`PROVIDERS` may have been modified since import.

    Returns:
        Sorted provider names and aliases, recomputed from the live table.
    """
    return tuple(sorted(set(PROVIDERS) | set(_ALIASES)))


def canonical_provider(provider: str) -> str:
    """Normalise a provider name, resolving aliases.

    Args:
        provider: A provider name or alias, e.g. ``"moonshot"`` or ``"Kimi"``.
            Case and surrounding whitespace are ignored. ``None`` is tolerated.

    Returns:
        The canonical name, e.g. ``"kimi"``. Names that are not known aliases
        are returned lowercased but otherwise unchanged, so callers can still
        look them up and get a sensible error for genuinely unknown providers.
    """
    key = (provider or "").strip().lower()
    return _ALIASES.get(key, key)


def lookup(provider: str) -> Provider:
    """Find the :class:`~agentbook.providers.models.Provider` for a name.

    Args:
        provider: A provider name or alias.

    Returns:
        The registered provider specification.

    Raises:
        ValueError: If the name matches no registry entry or alias. The message
            lists the supported names.
    """
    key = canonical_provider(provider)
    if key not in PROVIDERS:
        supported = ", ".join(sorted(PROVIDERS))
        raise ValueError(f"Unsupported provider: {provider!r}. Supported: {supported}")
    return PROVIDERS[key]
