"""
Manages a pool of Groq API keys (stored in MongoDB) and proactively picks a
key that has enough remaining TPM/TPD/RPM/RPD headroom for a request BEFORE
calling Groq, instead of trying a key and reacting to a 429 after the fact.

Flow per request:
  1. reserve_client_for_function(function_name, model) picks the
     least-loaded active key that has at least TOKEN_BUFFER_FACTORx the
     function's max token budget remaining in *both* its minute and day
     windows (and at least 1 request remaining in both), then atomically
     reserves that many tokens against the key. If no key clears the
     buffer, it falls back to the least-loaded key anyway (with a warning)
     rather than blocking the request outright.
  2. The actual Groq call is made with that key.
  3. finalize_usage(...) corrects the reservation to the real token count
     (from completion.usage) and logs the request to `token_usage` for the
     dashboard.
  4. release_reservation(...) is only used as a safety net if a call still
     somehow 429s or errors, so a failed attempt doesn't permanently eat
     into that key's budget.

Call init_on_startup() once when your app boots (e.g. a FastAPI startup
event) so stale minute/day windows get reset before the first request.
"""

import os
from typing import Optional

import groq

# Adjust this import to match your project layout, e.g. `from app.db.mongo_client import ...`
import app.services.mongo_client as mongo_client

# --- API keys come from .env, not Mongo -------------------------------------
# GROQ_API_KEYS="gsk_xxx1,gsk_xxx2,gsk_xxx3" in your .env file.
# Each key gets a positional label (key_1, key_2, ...) that's what actually
# gets stored in Mongo (see mongo_client.ensure_api_key_label) and used to
# track usage. The real key string never leaves this process/the .env file.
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

# --- Real Groq rate limits (from the account's Limits page) -----------------
# rpm/rpd = requests per minute/day, tpm/tpd = tokens per minute/day.
# `None` means that model doesn't have that kind of limit (e.g. whisper has
# no token limit, only audio-seconds, which isn't tracked here yet).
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
    # whisper models are audio-seconds limited (ASH/ASD), not token limited --
    # not handled by this token-based selector yet.
}

# Max tokens each function is expected to use in a single call, used both to
# pre-check headroom and as the amount reserved before the call is made.
FUNCTION_TOKEN_BUDGET: dict[str, int] = {
    "classify_image": 3_500,
    "analyze_image": 4_000,
    "get_recommandations": 4_000,
}

# A key only "qualifies" for a request if it has at least this many multiples
# of the function's token budget free in its current minute/day windows.
TOKEN_BUFFER_FACTOR = 2

# One groq.Groq instance per API key for the process lifetime -- it's
# thread-safe and pools connections, so don't recreate it per call.
_client_cache: dict[str, groq.Groq] = {}


def get_groq_client(api_key: str) -> groq.Groq:
    if api_key not in _client_cache:
        _client_cache[api_key] = groq.Groq(api_key=api_key)
    return _client_cache[api_key]


def init_on_startup() -> None:
    """
    Call once at process startup:
      1. Registers/updates every label from GROQ_API_KEYS in Mongo (active=True),
         so newly added keys get tracked and the pool always matches the .env file.
      2. Resets any stale usage windows (minute/day) left over from before a restart.
    """
    print(_LABEL_TO_KEY)
    for label in _LABEL_TO_KEY:
        mongo_client.ensure_api_key_label(label, active=True)
    mongo_client.init_usage_on_startup(list(MODEL_LIMITS.keys()))


def _remaining(limit: Optional[int], used: int) -> float:
    return float("inf") if limit is None else limit - used


def _key_capacity(key_label: str, model: str, required_tokens: int) -> tuple[bool, float]:
    """
    Returns (qualifies, remaining_tpm) for this key+model.
    qualifies == True means this key has >= TOKEN_BUFFER_FACTOR x
    required_tokens free in both its minute and day windows, and at least
    one request free in both.
    """
    limits = MODEL_LIMITS.get(model)
    usage = mongo_client.get_key_usage(key_label, model)

    if limits is None:
        # Unknown model -- no limit data to check against, let it through.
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


def reserve_client_for_function(
    function_name: str, model: str, exclude_labels: Optional[set[str]] = None
) -> tuple[groq.Groq, str, int]:
    """
    Picks the best available key for this function/model, reserves its
    token budget against that key, and returns (client, key_label,
    reserved_tokens). Caller must eventually call finalize_usage(...) on
    success or release_reservation(...) on failure.
    """
    exclude_labels = exclude_labels or set()
    required_tokens = FUNCTION_TOKEN_BUDGET.get(function_name)
    if required_tokens is None:
        raise ValueError(
            f"No token budget configured for function '{function_name}'. "
            f"Add it to FUNCTION_TOKEN_BUDGET."
        )

    keys = [k for k in mongo_client.get_active_api_keys() if k["label"] not in exclude_labels]
    if not keys:
        raise RuntimeError(
            "No active Groq API keys available (either GROQ_API_KEYS is empty, or all "
            f"were already tried for this request: {exclude_labels}). "
            "Set GROQ_API_KEYS in your .env as a comma-separated list of keys."
        )

    # Lazily reset any stale minute/day windows before reading usage.
    for k in keys:
        mongo_client.reset_window_if_stale(k["label"], model, "minute", mongo_client.MINUTE_WINDOW_SECONDS)
        mongo_client.reset_window_if_stale(k["label"], model, "day", mongo_client.DAY_WINDOW_SECONDS)

    scored = []
    for k in keys:
        qualifies, remaining_tpm = _key_capacity(k["label"], model, required_tokens)
        scored.append((qualifies, remaining_tpm, k))

    # Qualifying keys first, then most headroom first among ties.
    scored.sort(key=lambda x: (not x[0], -x[1]))
    best_qualifies, _, best_key = scored[0]

    if not best_qualifies:
        print(
            f"[key_manager] WARNING: no active key has {TOKEN_BUFFER_FACTOR}x headroom "
            f"({required_tokens} tokens needed) for '{function_name}' on model '{model}'. "
            f"Falling back to the least-loaded key ('{best_key['label']}') anyway."
        )

    mongo_client.reserve_tokens(best_key["label"], model, required_tokens)
    actual_key = _LABEL_TO_KEY.get(best_key["label"])
    if actual_key is None:
        raise RuntimeError(
            f"Label '{best_key['label']}' is active in Mongo but has no matching entry "
            f"in GROQ_API_KEYS -- was it removed from .env without deactivating in Mongo? "
            f"Call mongo_client.deactivate_api_key('{best_key['label']}') to fix."
        )
    return get_groq_client(actual_key), best_key["label"], required_tokens


def finalize_usage(key_label: str, model: str, function_name: str, usage, reserved_tokens: int) -> None:
    """
    Corrects the reservation to the real token count and logs the request
    for the usage dashboard. `usage` is the Groq SDK `completion.usage`.
    """
    actual_total = getattr(usage, "total_tokens", 0) or 0
    mongo_client.adjust_reserved_tokens(key_label, model, actual_total - reserved_tokens)
    mongo_client.log_token_usage(
        key_label=key_label,
        model=model,
        function=function_name,
        input_tokens=getattr(usage, "prompt_tokens", 0) or 0,
        output_tokens=getattr(usage, "completion_tokens", 0) or 0,
        total_tokens=actual_total,
    )


def release_reservation(key_label: str, model: str, reserved_tokens: int) -> None:
    """Safety net: releases a reservation for a request that never completed."""
    mongo_client.adjust_reserved_tokens(key_label, model, -reserved_tokens)


if __name__ == "__main__":
    keys = _load_keys_from_env()
    print(keys)