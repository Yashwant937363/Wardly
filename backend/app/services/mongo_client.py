import os
import time
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo import MongoClient
from typing import Any


client = MongoClient(os.getenv("MONGODB_URI"))
db = client["wardly"]
collection = db["wardrobe_items"]

# --- Groq key pool + token usage tracking -----------------------------------
# api_keys: {"_id", "label" (unique, human-readable), "key" (the actual Groq
#            API key), "active": bool}
# token_usage: one document per completed Groq request, used both to decide
#              which key to use next (least-loaded wins) and, later, to build
#              a usage dashboard.
api_keys_collection = db["api_keys"]
token_usage_collection = db["token_usage"]


def save_wardrobe_item(document: dict):
    t0 = time.time()
    collection.insert_one(document)
    print(f"save document: {time.time() - t0:.2f}s")

def _get_wardrobe_collection():
    """
    Lazily create a single MongoClient for the process lifetime (MongoClient
    is thread-safe and pools connections internally, so it should NOT be
    recreated per call/request).
    """
    return collection

def _mongo_safe(value: Any) -> Any:
    """
    Recursively convert bson.ObjectId (and anything else Mongo might inject,
    like datetimes are fine but ObjectId is not) into JSON-safe types before
    handing a document back to FastAPI's response encoder.
    """
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, dict):
        return {k: _mongo_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_mongo_safe(v) for v in value]
    return value


# --- Groq API key pool -------------------------------------------------------
# IMPORTANT: the actual API key strings are NOT stored here. Only a `label`
# and `active` flag live in Mongo -- the real key values live in a .env file
# (comma-separated) and are loaded/matched to these labels by key_manager.py.
# This collection just tracks which labels exist and whether they're active.

def get_active_api_keys() -> list[dict]:
    """
    Returns all API key label documents flagged active=True, e.g.
    [{"label": "key_1", "active": True}, ...]. No key material is present --
    key_manager.py resolves label -> actual key from the loaded .env values.
    """
    return list(api_keys_collection.find({"active": True}, {"label": 1, "active": 1}))


def ensure_api_key_label(label: str, active: bool = True) -> None:
    """
    Registers/updates a label in the pool (no key material). Called by
    key_manager on startup for every label derived from the .env key list,
    so Mongo always has an active/inactive record to track usage against.
    Safe to call repeatedly -- upserts, doesn't touch existing usage data.
    """
    api_keys_collection.update_one(
        {"label": label},
        {"$set": {"label": label, "active": active}},
        upsert=True,
    )


def deactivate_api_key(label: str) -> None:
    """
    Flip a key to inactive, e.g. if it's been removed from the .env list or
    Groq flags it as invalid/expired. Doesn't delete it, so its historical
    usage stays in token_usage.
    """
    api_keys_collection.update_one({"label": label}, {"$set": {"active": False}})


# --- Token usage logging (feeds key selection now, dashboard later) --------

def log_token_usage(
    key_label: str,
    model: str,
    function: str,
    input_tokens: int,
    output_tokens: int,
    total_tokens: int,
) -> None:
    """Persist one request's token usage."""
    token_usage_collection.insert_one(
        {
            "key_label": key_label,
            "model": model,
            "function": function,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "timestamp": datetime.now(timezone.utc),
        }
    )


def get_usage_in_window(model: str, since: datetime) -> dict[str, dict[str, int]]:
    """
    Aggregates token usage per key for `model` since `since`.
    Returns {key_label: {"tokens": total_tokens_sum, "requests": request_count}}.
    Used by key_manager to figure out which key has the most headroom left
    in the current rate-limit window.
    """
    pipeline = [
        {"$match": {"model": model, "timestamp": {"$gte": since}}},
        {
            "$group": {
                "_id": "$key_label",
                "tokens": {"$sum": "$total_tokens"},
                "requests": {"$sum": 1},
            }
        },
    ]
    result: dict[str, dict[str, int]] = {}
    for doc in token_usage_collection.aggregate(pipeline):
        result[doc["_id"]] = {"tokens": doc["tokens"], "requests": doc["requests"]}
    return result


# --- Per-key, per-model rolling usage windows (minute + day) ---------------
# Stored directly on the api_keys document so key selection is a cheap
# find_one instead of an aggregation over the whole token_usage history:
#   api_keys.usage.<model>.minute = {tokens, requests, window_start}
#   api_keys.usage.<model>.day    = {tokens, requests, window_start}
#
# NOTE: "day" here is a rolling 24h window from window_start, not a calendar
# day / fixed UTC reset time. Groq's actual TPD/RPD reset schedule isn't
# published as far as I know, so a rolling window is the conservative choice
# (it never lets you think you have more headroom than you do).

MINUTE_WINDOW_SECONDS = 60
DAY_WINDOW_SECONDS = 24 * 60 * 60

_USAGE_DEFAULT = {"tokens": 0, "requests": 0, "window_start": None}


def _safe_model_key(model: str) -> str:
    """
    Some model names contain literal dots (e.g. 'qwen/qwen3.6-27b'), which
    would otherwise be misread as nested-field separators in Mongo's dot
    notation (usage.qwen/qwen3.6-27b.minute would nest into
    qwen/qwen3 -> 6-27b -> minute instead of one model key). Replace dots
    with a safe placeholder before building any field path.
    """
    return model.replace(".", "__DOT__")


def get_key_usage(key_label: str, model: str) -> dict:
    """Returns {'minute': {...}, 'day': {...}} for this key+model, defaulting to zero."""
    model_key = _safe_model_key(model)
    doc = api_keys_collection.find_one({"label": key_label}, {f"usage.{model_key}": 1}) or {}
    usage = doc.get("usage", {}).get(model_key, {})
    return {
        "minute": {**_USAGE_DEFAULT, **usage.get("minute", {})},
        "day": {**_USAGE_DEFAULT, **usage.get("day", {})},
    }


def reset_window_if_stale(key_label: str, model: str, window: str, window_seconds: int) -> None:
    """
    If this key+model+window has never been set, or its window_start is older
    than window_seconds, zero it out and start a fresh window at now().
    Cheap no-op if the window is still current.
    """
    now = datetime.now(timezone.utc)
    threshold = now - timedelta(seconds=window_seconds)
    path = f"usage.{_safe_model_key(model)}.{window}"
    api_keys_collection.update_one(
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


def reserve_tokens(key_label: str, model: str, tokens: int, requests: int = 1) -> None:
    """
    Atomically books `tokens`/`requests` against this key's minute AND day
    counters before the actual Groq call is made, so two near-simultaneous
    requests can't both think the same key has room.
    """
    model_key = _safe_model_key(model)
    api_keys_collection.update_one(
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


def adjust_reserved_tokens(key_label: str, model: str, token_delta: int) -> None:
    """
    Corrects a prior reservation once real usage is known: token_delta is
    (actual_total_tokens - reserved_tokens). Pass a negative reserved amount
    (i.e. token_delta = -reserved_tokens) to fully release a reservation for
    a request that never completed (error / retry-on-another-key).
    """
    if token_delta == 0:
        return
    model_key = _safe_model_key(model)
    api_keys_collection.update_one(
        {"label": key_label},
        {
            "$inc": {
                f"usage.{model_key}.minute.tokens": token_delta,
                f"usage.{model_key}.day.tokens": token_delta,
            }
        },
    )


def init_usage_on_startup(models: list[str]) -> None:
    """
    Call once when the app process starts. For every active key and every
    tracked model, checks whether the stored minute/day window is stale
    (e.g. the server was down past the window boundary) and resets it to
    zero if so -- so a restart doesn't carry over usage against a window
    that's already expired, but a quick restart correctly keeps counting
    against the still-current window.
    """
    keys = get_active_api_keys()
    for k in keys:
        for model in models:
            reset_window_if_stale(k["label"], model, "minute", MINUTE_WINDOW_SECONDS)
            reset_window_if_stale(k["label"], model, "day", DAY_WINDOW_SECONDS)
    print(f"[mongo_client] Initialized usage windows for {len(keys)} key(s) x {len(models)} model(s).")


# --- Dashboard queries -------------------------------------------------------
# Read-only aggregations over token_usage for the usage dashboard. All of
# these hit the raw per-request log (not the live minute/day counters on
# api_keys), so they reflect full history rather than just the current
# rate-limit window.
 
def get_tracked_models() -> list[str]:
    """
    Distinct models that have ever actually been logged. Falls back to the
    app's two known models if nothing has been logged yet, so the dashboard
    isn't empty on day one.
    """
    models = token_usage_collection.distinct("model")
    return models or ["qwen/qwen3.6-27b", "openai/gpt-oss-120b"]
 
 
def get_usage_totals(since: datetime) -> dict:
    """Total tokens + request count logged since `since`."""
    pipeline = [
        {"$match": {"timestamp": {"$gte": since}}},
        {"$group": {"_id": None, "tokens": {"$sum": "$total_tokens"}, "requests": {"$sum": 1}}},
    ]
    result = list(token_usage_collection.aggregate(pipeline))
    if not result:
        return {"tokens": 0, "requests": 0}
    return {"tokens": result[0]["tokens"], "requests": result[0]["requests"]}
 
 
def get_usage_grouped(since: datetime, group_field: str) -> list[dict]:
    """Tokens + requests since `since`, grouped by `group_field` (e.g. 'model' or 'function')."""
    pipeline = [
        {"$match": {"timestamp": {"$gte": since}}},
        {
            "$group": {
                "_id": f"${group_field}",
                "tokens": {"$sum": "$total_tokens"},
                "requests": {"$sum": 1},
            }
        },
        {"$sort": {"tokens": -1}},
    ]
    return [
        {"name": doc["_id"], "tokens": doc["tokens"], "requests": doc["requests"]}
        for doc in token_usage_collection.aggregate(pipeline)
    ]
 
 
def get_recent_usage_logs(limit: int = 25) -> list[dict]:
    """Most recent individual requests, newest first, for a raw activity table."""
    docs = token_usage_collection.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit)
    return list(docs)