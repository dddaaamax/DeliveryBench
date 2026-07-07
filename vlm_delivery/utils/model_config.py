# -*- coding: utf-8 -*-

"""
Shared model/API configuration helpers for DeliveryBench.

This module centralizes how we:
- load `vlm_delivery/input/models.json`
- merge default + per-agent model settings
- resolve API keys from env vars (or optional inline config)

The goal is to keep `.py` scripts and notebooks aligned and to support
different providers / keys for different agents.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple


_PROVIDER_DEFAULT_KEY_ENVS: Dict[str, Tuple[str, ...]] = {
    "openai": ("OPENAI_API_KEY", "OPENAI_KEY"),
    "openrouter": ("OPENROUTER_API_KEY", "OPENROUTER_KEY"),
    "deepseek": ("DEEPSEEK_API_KEY", "OPENAI_API_KEY", "OPENAI_KEY"),
}


def load_models_config(base_dir: str | Path) -> Dict[str, Any]:
    models_path = Path(base_dir) / "vlm_delivery" / "input" / "models.json"
    with models_path.open("r", encoding="utf-8") as f:
        return json.load(f) or {}


def get_agent_model_config(agent_id: str | int, models_config: Dict[str, Any]) -> Dict[str, Any]:
    agents = models_config.get("agents", {}) or {}
    default = models_config.get("default", {}) or {}
    cfg = dict(default)

    # Optional shared agent-level template.
    agent_default = agents.get("default", {}) or {}
    cfg.update(agent_default)

    agent_cfg = agents.get(str(agent_id), {}) or {}
    cfg.update(agent_cfg)
    return cfg


def list_configured_agent_ids(models_config: Dict[str, Any], fallback_count: int = 1) -> List[str]:
    agents = models_config.get("agents", {}) or {}
    ids = [str(k) for k in agents.keys() if str(k).isdigit()]
    if ids:
        return sorted(ids, key=lambda x: int(x))
    return [str(i) for i in range(1, int(fallback_count) + 1)]


def _iter_explicit_key_envs(cfg: Dict[str, Any]) -> Iterable[str]:
    one = cfg.get("api_key_env")
    if isinstance(one, str) and one.strip():
        yield one.strip()

    many = cfg.get("api_key_envs")
    if isinstance(many, (list, tuple)):
        for item in many:
            if isinstance(item, str) and item.strip():
                yield item.strip()


def get_api_key_candidates(provider: str, cfg: Dict[str, Any]) -> List[str]:
    seen = set()
    ordered: List[str] = []

    for env_name in _iter_explicit_key_envs(cfg):
        if env_name not in seen:
            seen.add(env_name)
            ordered.append(env_name)

    for env_name in _PROVIDER_DEFAULT_KEY_ENVS.get((provider or "").lower(), ()):
        if env_name not in seen:
            seen.add(env_name)
            ordered.append(env_name)

    return ordered


def resolve_api_key(provider: str, cfg: Dict[str, Any]) -> Tuple[str, str]:
    inline_key = cfg.get("api_key")
    if isinstance(inline_key, str) and inline_key.strip():
        return inline_key.strip(), "inline:api_key"

    for env_name in get_api_key_candidates(provider, cfg):
        value = os.getenv(env_name)
        if value:
            return value, f"env:{env_name}"

    candidates = ", ".join(get_api_key_candidates(provider, cfg)) or "no known env vars"
    raise RuntimeError(
        f"Missing API key for provider={provider}. "
        f"Set one of: {candidates}, or provide api_key/api_key_env in models.json."
    )

