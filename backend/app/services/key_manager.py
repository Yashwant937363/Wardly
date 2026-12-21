import os
from typing import Optional

import groq

from app.db.api_keys import (
    DAY_WINDOW_SECONDS,
    MINUTE_WINDOW_SECONDS,
    adjust_reserved_tokens,
    ensure_api_key_label,
    get_active_api_keys,
    get_key_usage,
    init_usage_on_startup,
    reserve_tokens,
    reset_window_if_stale,
)
from app.db.token_usage import log_token_usage

def _load_keys_from_env() -> dict[str, str]:
    raw = os.getenv("GROQ_API_KEYS", "")
    keys = [k.strip() for k in raw.split(",") if k.strip()]
    if not keys:
        raise RuntimeError(
            "GROQ_API_KEYS is not set (or empty) in the environment. "
            "Set it to a comma-separated list of Groq API keys, e.g. "
            "GROQ_API_KEYS=gsk_xxx1,gsk_xxx2"
        )
    return {f"key_{i + 1}": key for i, key in enumerate(keys)}


_LABEL_TO_KEY: dict[str, str] = _load_keys_from_env()

MODEL_LIMITS: dict[str, dict[str, Optional[int]]] = {
    "canopylabs/orpheus-arabic-saudi": {"rpm": 10, "rpd": 100, "tpm": 1_200, "tpd": 3_600},
    "canopylabs/orpheus-v1-english":   {"rpm": 10, "rpd": 100, "tpm": 1_200, "tpd": 3_600},
    "groq/compound":                  {"rpm": 30, "rpd": 250, "tpm": 70_000, "tpd": None},
    "groq/compound-mini":             {"rpm": 30, "rpd": 250, "tpm": 70_000, "tpd": None},
    "llama-3.1-8b-instant":           {"rpm": 30, "rpd": 14_400, "tpm": 6_000, "tpd": 500_000},
    "llama-3.3-70b-versatile":        {"rpm": 30, "rpd": 1_000, "tpm": 12_000, "tpd": 100_000},
    "meta-llama/llama-prompt-guard-2-22m": {"rpm": 30, "rpd": 14_400, "tpm": 15_000, "tpd": 500_000},
    "meta-llama/llama-prompt-guard-2-86m": {"rpm": 30, "rpd": 14_400, "tpm": 15_000, "tpd": 500_000},
    "openai/gpt-oss-120b":            {"rpm": 30, "rpd": 1_000, "tpm": 8_000, "tpd": 200_000},
    "openai/gpt-oss-20b":             {"rpm": 30, "rpd": 1_000, "tpm": 8_000, "tpd": 200_000},
    "openai/gpt-oss-safeguard-20b":   {"rpm": 30, "rpd": 1_000, "tpm": 8_000, "tpd": 200_000},
    "qwen/qwen3.6-27b":               {"rpm": 30, "rpd": 1_000, "tpm": 8_000, "tpd": 200_000},
}

FUNCTION_TOKEN_BUDGET: dict[str, int] = {
    "classify_image": 3_500,
    "analyze_image": 4_000,
    "get_recommandations": 4_000,
    "generate_item_description": 2_500,
    "agent_chat": 2000,
}

TOKEN_BUFFER_FACTOR = 2

_client_cache: dict[str, groq.Groq] = {}


def get_groq_client(api_key: str) -> groq.Groq:
    if api_key not in _client_cache:
        _client_cache[api_key] = groq.Groq(api_key=api_key)
    return _client_cache[api_key]


async def init_on_startup() -> None:
    """
    Call once at process startup:
      1. Registers/updates every label from GROQ_API_KEYS in Mongo (active=True),
         so newly added keys get tracked and the pool always matches the .env file.
      2. Resets any stale usage windows (minute/day) left over from before a restart.
    """
    for label in _LABEL_TO_KEY:
        await ensure_api_key_label(label, active=True)
    await init_usage_on_startup(list(MODEL_LIMITS.keys()))


def _remaining(limit: Optional[int], used: int) -> float:
    return float("inf") if limit is None else limit - used


async def _key_capacity(key_label: str, model: str, required_tokens: int) -> tuple[bool, float]:
    """
    Returns (qualifies, remaining_tpm) for this key+model.
    """
    limits = MODEL_LIMITS.get(model)
    usage = await get_key_usage(key_label, model)

    if limits is None:
        return True, float("inf")

    remaining_tpm = _remaining(limits["tpm"], usage["minute"]["tokens"])
    remaining_tpd = _remaining(limits["tpd"], usage["day"]["tokens"])
    remaining_rpm = _remaining(limits["rpm"], usage["minute"]["requests"])
    remaining_rpd = _remaining(limits["rpd"], usage["day"]["requests"])

    qualifies = (
        remaining_tpm >= required_tokens * TOKEN_BUFFER_FACTOR
        and remaining_tpd >= required_tokens * TOKEN_BUFFER_FACTOR
        and remaining_rpm >= 1
        and remaining_rpd >= 1
    )
    return qualifies, remaining_tpm


async def reserve_client_for_function(
    function_name: str, model: str, exclude_labels: Optional[set[str]] = None
) -> tuple[groq.Groq, str, int]:
    """
    Picks the best available key for this function/model, reserves its
    token budget against that key, and returns (client, key_label,
    reserved_tokens).
    """
    exclude_labels = exclude_labels or set()
    required_tokens = FUNCTION_TOKEN_BUDGET.get(function_name)
    if required_tokens is None:
        raise ValueError(
            f"No token budget configured for function '{function_name}'. "
            f"Add it to FUNCTION_TOKEN_BUDGET."
        )

    active_keys = await get_active_api_keys()
    keys = [k for k in active_keys if k["label"] not in exclude_labels]
    if not keys:
        raise RuntimeError(
            "No active Groq API keys available (either GROQ_API_KEYS is empty, or all "
            f"were already tried for this request: {exclude_labels}). "
            "Set GROQ_API_KEYS in your .env as a comma-separated list of keys."
        )

    for k in keys:
        await reset_window_if_stale(k["label"], model, "minute", MINUTE_WINDOW_SECONDS)
        await reset_window_if_stale(k["label"], model, "day", DAY_WINDOW_SECONDS)

    scored = []
    for k in keys:
        qualifies, remaining_tpm = await _key_capacity(k["label"], model, required_tokens)
        scored.append((qualifies, remaining_tpm, k))

    scored.sort(key=lambda x: (not x[0], -x[1]))
    best_qualifies, _, best_key = scored[0]

    if not best_qualifies:
        print(
            f"[key_manager] WARNING: no active key has {TOKEN_BUFFER_FACTOR}x headroom "
            f"({required_tokens} tokens needed) for '{function_name}' on model '{model}'. "
            f"Falling back to the least-loaded key ('{best_key['label']}') anyway."
        )

    await reserve_tokens(best_key["label"], model, required_tokens)
    actual_key = _LABEL_TO_KEY.get(best_key["label"])
    if actual_key is None:
        raise RuntimeError(
            f"Label '{best_key['label']}' is active in Mongo but has no matching entry "
            f"in GROQ_API_KEYS -- was it removed from .env without deactivating in Mongo? "
            f"Call mongo_client.deactivate_api_key('{best_key['label']}') to fix."
        )
    return get_groq_client(actual_key), best_key["label"], required_tokens


async def finalize_usage(key_label: str, model: str, function_name: str, usage, reserved_tokens: int) -> None:
    actual_total = getattr(usage, "total_tokens", 0) or 0
    await adjust_reserved_tokens(key_label, model, actual_total - reserved_tokens)
    await log_token_usage(
        key_label=key_label,
        model=model,
        function=function_name,
        input_tokens=getattr(usage, "prompt_tokens", 0) or 0,
        output_tokens=getattr(usage, "completion_tokens", 0) or 0,
        total_tokens=actual_total,
    )


async def release_reservation(key_label: str, model: str, reserved_tokens: int) -> None:
    await adjust_reserved_tokens(key_label, model, -reserved_tokens)