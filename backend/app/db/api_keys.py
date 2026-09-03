from datetime import datetime, timedelta, timezone
from app.models.api_key import ApiKeyDocument

# --- Groq API key pool -------------------------------------------------------
# IMPORTANT: the actual API key strings are NOT stored here. Only a `label`
# and `active` flag live in Mongo -- the real key values live in a .env file
# (comma-separated) and are loaded/matched to these labels by key_manager.py.
# This collection just tracks which labels exist and whether they're active.

async def get_active_api_keys() -> list[dict]:
    """
    Returns all API key label documents flagged active=True, e.g.
    [{"label": "key_1", "active": True}, ...]. No key material is present --
    key_manager.py resolves label -> actual key from the loaded .env values.
    """
    keys = await ApiKeyDocument.find(ApiKeyDocument.active == True).to_list()
    return [{"label": k.label, "active": k.active} for k in keys]


async def ensure_api_key_label(label: str, active: bool = True) -> None:
    """
    Registers/updates a label in the pool (no key material). Called by
    key_manager on startup for every label derived from the .env key list,
    so Mongo always has an active/inactive record to track usage against.
    Safe to call repeatedly -- upserts, doesn't touch existing usage data.
    """
    doc = await ApiKeyDocument.find_one(ApiKeyDocument.label == label)
    if doc is None:
        doc = ApiKeyDocument(label=label, active=active)
        await doc.insert()
    else:
        doc.active = active
        await doc.save()


async def deactivate_api_key(label: str) -> None:
    """
    Flip a key to inactive, e.g. if it's been removed from the .env list or
    Groq flags it as invalid/expired. Doesn't delete it, so its historical
    usage stays in token_usage.
    """
    doc = await ApiKeyDocument.find_one(ApiKeyDocument.label == label)
    if doc:
        doc.active = False
        await doc.save()


def _safe_model_key(model: str) -> str:
    """
    Some model names contain literal dots (e.g. 'qwen/qwen3.6-27b'), which
    would otherwise be misread as nested-field separators in Mongo's dot
    notation (usage.qwen/qwen3.6-27b.minute would nest into
    qwen/qwen3 -> 6-27b -> minute instead of one model key). Replace dots
    with a safe placeholder before building any field path.
    """
    return model.replace(".", "__DOT__")


MINUTE_WINDOW_SECONDS = 60
DAY_WINDOW_SECONDS = 24 * 60 * 60

_USAGE_DEFAULT = {"tokens": 0, "requests": 0, "window_start": None}

async def get_key_usage(key_label: str, model: str) -> dict:
    """Returns {'minute': {...}, 'day': {...}} for this key+model, defaulting to zero."""
    model_key = _safe_model_key(model)
    doc = await ApiKeyDocument.find_one(ApiKeyDocument.label == key_label)
    if not doc or not doc.usage:
        usage = {}
    else:
        usage = doc.usage.get(model_key, {})
    return {
        "minute": {**_USAGE_DEFAULT, **usage.get("minute", {})},
        "day": {**_USAGE_DEFAULT, **usage.get("day", {})},
    }

async def reset_window_if_stale(key_label: str, model: str, window: str, window_seconds: int) -> None:
    """
    If this key+model+window has never been set, or its window_start is older
    than window_seconds, zero it out and start a fresh window at now().
    Cheap no-op if the window is still current.
    """
    now = datetime.now(timezone.utc)
    threshold = now - timedelta(seconds=window_seconds)
    path = f"usage.{_safe_model_key(model)}.{window}"
    collection = ApiKeyDocument.get_pymongo_collection()
    await collection.update_one(
        {
            "label": key_label,
            "$or": [
                {f"{path}.window_start": {"$exists": False}},
                {f"{path}.window_start": None},
                {f"{path}.window_start": {"$lt": threshold}},
            ],
        },
        {"$set": {f"{path}.tokens": 0, f"{path}.requests": 0, f"{path}.window_start": now}},
    )


async def reserve_tokens(key_label: str, model: str, tokens: int, requests: int = 1) -> None:
    """
    Atomically books `tokens`/`requests` against this key's minute AND day
    counters before the actual Groq call is made, so two near-simultaneous
    requests can't both think the same key has room.
    """
    model_key = _safe_model_key(model)
    collection = ApiKeyDocument.get_pymongo_collection()
    await collection.update_one(
        {"label": key_label},
        {
            "$inc": {
                f"usage.{model_key}.minute.tokens": tokens,
                f"usage.{model_key}.minute.requests": requests,
                f"usage.{model_key}.day.tokens": tokens,
                f"usage.{model_key}.day.requests": requests,
            }
        },
    )


async def adjust_reserved_tokens(key_label: str, model: str, token_delta: int) -> None:
    """
    Corrects a prior reservation once real usage is known: token_delta is
    (actual_total_tokens - reserved_tokens). Pass a negative reserved amount
    (i.e. token_delta = -reserved_tokens) to fully release a reservation for
    a request that never completed (error / retry-on-another-key).
    """
    if token_delta == 0:
        return
    model_key = _safe_model_key(model)
    collection = ApiKeyDocument.get_pymongo_collection()
    await collection.update_one(
        {"label": key_label},
        {
            "$inc": {
                f"usage.{model_key}.minute.tokens": token_delta,
                f"usage.{model_key}.day.tokens": token_delta,
            }
        },
    )


async def init_usage_on_startup(models: list[str]) -> None:
    """
    Call once when the app process starts. For every active key and every
    tracked model, checks whether the stored minute/day window is stale
    (e.g. the server was down past the window boundary) and resets it to
    zero if so -- so a restart doesn't carry over usage against a window
    that's already expired, but a quick restart correctly keeps counting
    against the still-current window.
    """
    keys = await get_active_api_keys()
    for k in keys:
        for model in models:
            await reset_window_if_stale(k["label"], model, "minute", MINUTE_WINDOW_SECONDS)
            await reset_window_if_stale(k["label"], model, "day", DAY_WINDOW_SECONDS)
    print(f"[mongo_client] Initialized usage windows for {len(keys)} key(s) x {len(models)} model(s).")
