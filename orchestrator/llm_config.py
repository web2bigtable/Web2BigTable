"""Unified LLM configuration helpers for Web2BigTable.

Supports both commercial APIs (OpenRouter, OpenAI) and self-hosted open-weight
models exposed via any OpenAI-compatible endpoint (vLLM, SGLang, Ollama, LiteLLM).

Environment variable precedence (for orchestrator / workers / reflection):
1. Explicit function arguments (e.g. from CLI flags)
2. Role-specific env vars:
   - Orchestrator: ORCHESTRATOR_MODEL / ORCHESTRATOR_API_KEY / ORCHESTRATOR_BASE_URL
   - Worker:       WORKER_MODEL / WORKER_API_KEY / WORKER_BASE_URL
   - Reflection:   REFLECT_MODEL / REFLECT_API_KEY / REFLECT_BASE_URL
   - Generic:      LLM_MODEL / LLM_API_KEY / LLM_BASE_URL / LLM_API
3. Legacy OpenRouter fallback:
   - OPENROUTER_MODEL / OPENROUTER_API_KEY / OPENROUTER_BASE_URL
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping


DEFAULT_OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_ORCHESTRATOR_MODEL = "openai/gpt-5-mini"
DEFAULT_WORKER_MODEL = "google/gemini-3-flash-preview"
DEFAULT_REASONING_EFFORT = "high"


@dataclass(frozen=True)
class LLMConfig:
    model: str
    api_key: str
    base_url: str | None
    api_provider: str  # "openrouter" or "openai"
    reasoning_effort: str | None = DEFAULT_REASONING_EFFORT


def _infer_provider(base_url: str | None, explicit_api: str | None = None) -> str:
    if explicit_api and explicit_api.strip():
        return explicit_api.strip().lower()
    if base_url and "openrouter.ai" in base_url.lower():
        return "openrouter"
    if base_url:
        return "openai"
    if (
        os.getenv("OPENROUTER_API_KEY")
        and not os.getenv("LLM_API_KEY")
        and not os.getenv("OPENAI_API_KEY")
    ):
        return "openrouter"
    return "openai"


def resolve_llm_config(
    *,
    role: str = "orchestrator",
    model: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    api_provider: str | None = None,
    default_model: str | None = None,
    reasoning_effort: str | None = None,
) -> LLMConfig:
    """Resolve model, API key, base URL, and provider for a given role."""
    role_prefix = role.upper()
    fallback_model = default_model or (
        DEFAULT_ORCHESTRATOR_MODEL if role == "orchestrator" else DEFAULT_WORKER_MODEL
    )

    resolved_model = (
        model
        or os.getenv(f"{role_prefix}_MODEL")
        or os.getenv("LLM_MODEL")
        or os.getenv("OPENROUTER_MODEL")
        or fallback_model
    )

    resolved_base_url = (
        base_url
        or os.getenv(f"{role_prefix}_BASE_URL")
        or os.getenv("LLM_BASE_URL")
        or os.getenv("OPENAI_BASE_URL")
        or os.getenv("OPENROUTER_BASE_URL")
    )

    resolved_api_key = (
        api_key
        or os.getenv(f"{role_prefix}_API_KEY")
        or os.getenv("LLM_API_KEY")
        or os.getenv("OPENAI_API_KEY")
        or os.getenv("OPENROUTER_API_KEY")
        or ""
    )

    provider = _infer_provider(
        resolved_base_url,
        explicit_api=api_provider or os.getenv(f"{role_prefix}_API") or os.getenv("LLM_API"),
    )

    if provider == "openrouter" and not resolved_base_url:
        resolved_base_url = DEFAULT_OPENROUTER_BASE_URL

    # Self-hosted OpenAI-compatible servers (vLLM / SGLang / Ollama) often
    # accept any non-empty placeholder key when authentication is disabled.
    if not resolved_api_key and resolved_base_url and provider == "openai":
        resolved_api_key = "EMPTY"

    resolved_effort = (
        reasoning_effort
        if reasoning_effort is not None
        else (
            os.getenv(f"{role_prefix}_REASONING_EFFORT")
            or os.getenv("LLM_REASONING_EFFORT")
            or os.getenv("REASONING_EFFORT")
            or DEFAULT_REASONING_EFFORT
        )
    )
    if resolved_effort and resolved_effort.strip().lower() in {"none", "off", "disabled", ""}:
        resolved_effort = None

    return LLMConfig(
        model=resolved_model,
        api_key=resolved_api_key,
        base_url=resolved_base_url,
        api_provider=provider,
        reasoning_effort=resolved_effort,
    )


def build_chat_model(
    *,
    role: str = "orchestrator",
    model: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    temperature: float = 0.0,
    default_model: str | None = None,
    reasoning_effort: str | None = None,
):
    """Create a LangChain ChatOpenAI instance for any OpenAI-compatible endpoint."""
    from langchain_openai import ChatOpenAI
    cfg = resolve_llm_config(
        role=role,
        model=model,
        api_key=api_key,
        base_url=base_url,
        default_model=default_model,
        reasoning_effort=reasoning_effort,
    )
    role_prefix = role.upper()
    temp_env = os.getenv(f"{role_prefix}_TEMPERATURE")
    eff_temp = float(temp_env) if (temp_env is not None and temp_env.strip() != "") else temperature
    kwargs: dict = {
        "model": cfg.model,
        "openai_api_key": cfg.api_key,
        "temperature": eff_temp,
    }
    max_tok_env = os.getenv(f"{role_prefix}_MAX_TOKENS") or os.getenv("LLM_MAX_TOKENS")
    if max_tok_env and max_tok_env.strip().isdigit():
        kwargs["max_tokens"] = int(max_tok_env.strip())
    pres_env = os.getenv(f"{role_prefix}_PRESENCE_PENALTY")
    if pres_env and pres_env.strip():
        kwargs["presence_penalty"] = float(pres_env.strip())
    if cfg.base_url:
        kwargs["openai_api_base"] = cfg.base_url
    extra_body: dict = {}
    if cfg.reasoning_effort:
        if cfg.api_provider == "openrouter":
            extra_body["reasoning"] = {"effort": cfg.reasoning_effort}
        elif not cfg.base_url or "openai.com" in cfg.base_url:
            kwargs["reasoning_effort"] = cfg.reasoning_effort
    elif "qwen3" in cfg.model.lower():
        extra_body["chat_template_kwargs"] = {"enable_thinking": False}
    if extra_body:
        kwargs["extra_body"] = extra_body
    kwargs.setdefault("max_retries", 10)
    return ChatOpenAI(**kwargs)


def build_worker_env(
    *,
    base_env: Mapping[str, str] | None = None,
    worker_model: str | None = None,
    worker_api_key: str | None = None,
    worker_base_url: str | None = None,
    worker_api: str | None = None,
    max_workers: int | None = None,
    disable_worker_skills: bool = False,
    frozen_worker_skills: bool = False,
    disable_workboard: bool = False,
    skills_dir: str | None = None,
    workboard_path: str | None = None,
    logs_dir: str | None = None,
) -> dict[str, str]:
    """Build subprocess environment variables for the MCP worker pool."""
    env = dict(os.environ if base_env is None else base_env)

    cfg = resolve_llm_config(
        role="worker",
        model=worker_model,
        api_key=worker_api_key,
        base_url=worker_base_url,
        api_provider=worker_api,
        default_model=DEFAULT_WORKER_MODEL,
    )

    env["LLM_API"] = cfg.api_provider
    env["LLM_MODEL"] = cfg.model
    if cfg.api_key:
        env["LLM_API_KEY"] = cfg.api_key
    if cfg.base_url:
        env["LLM_BASE_URL"] = cfg.base_url

    # Keep OPENROUTER_* synced when using openrouter for backwards compatibility
    if cfg.api_provider == "openrouter":
        env["OPENROUTER_MODEL"] = cfg.model
        if cfg.api_key:
            env["OPENROUTER_API_KEY"] = cfg.api_key
        if cfg.base_url:
            env["OPENROUTER_BASE_URL"] = cfg.base_url

    if max_workers is not None:
        env["MAX_WORKERS"] = str(max_workers)
    if disable_worker_skills:
        env["DISABLE_WORKER_SKILLS"] = "1"
    else:
        env.pop("DISABLE_WORKER_SKILLS", None)

    if frozen_worker_skills:
        env["FROZEN_WORKER_SKILLS"] = "1"
    else:
        env.pop("FROZEN_WORKER_SKILLS", None)

    if disable_workboard:
        env["DISABLE_WORKBOARD"] = "1"
    else:
        env.pop("DISABLE_WORKBOARD", None)

    if cfg.reasoning_effort:
        env["LLM_REASONING_EFFORT"] = cfg.reasoning_effort
    elif (os.getenv("WORKER_REASONING_EFFORT") or "").strip().lower() in {"none", "off", "disabled"}:
        env["LLM_REASONING_EFFORT"] = "off" 
    if skills_dir:
        env["ORCHESTRATOR_SKILLS_DIR"] = str(skills_dir)
    if workboard_path:
        env["WEB2BIGTABLE_WORKBOARD_PATH"] = str(workboard_path)
    if logs_dir:
        env["WEB2BIGTABLE_LOGS_DIR"] = str(logs_dir)

    return env
