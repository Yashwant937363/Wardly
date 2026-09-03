from datetime import datetime, timezone
from app.models.token_usage import TokenUsageDocument

# --- Token usage logging (feeds key selection now, dashboard later) --------

async def log_token_usage(
    key_label: str,
    model: str,
    function: str,
    input_tokens: int,
    output_tokens: int,
    total_tokens: int,
) -> None:
    """Persist one request's token usage."""
    doc = TokenUsageDocument(
        key_label=key_label,
        model=model,
        function=function,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        timestamp=datetime.now(timezone.utc),
    )
    await doc.insert()

async def get_usage_in_window(model: str, since: datetime) -> dict[str, dict[str, int]]:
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
    collection = TokenUsageDocument.get_pymongo_collection()
    async for doc in collection.aggregate(pipeline):
        result[doc["_id"]] = {"tokens": doc["tokens"], "requests": doc["requests"]}
    return result


# --- Dashboard queries -------------------------------------------------------
# Read-only aggregations over token_usage for the usage dashboard. All of
# these hit the raw per-request log (not the live minute/day counters on
# api_keys), so they reflect full history rather than just the current
# rate-limit window.
 
async def get_tracked_models() -> list[str]:
    """
    Distinct models that have ever actually been logged. Falls back to the
    app's two known models if nothing has been logged yet, so the dashboard
    isn't empty on day one.
    """
    collection = TokenUsageDocument.get_pymongo_collection()
    models = await collection.distinct("model")
    return models or ["qwen/qwen3.6-27b", "openai/gpt-oss-120b"]
 
 
async def get_usage_totals(since: datetime) -> dict:
    """Total tokens + request count logged since `since`."""
    pipeline = [
        {"$match": {"timestamp": {"$gte": since}}},
        {"$group": {"_id": None, "tokens": {"$sum": "$total_tokens"}, "requests": {"$sum": 1}}},
    ]
    collection = TokenUsageDocument.get_pymongo_collection()
    cursor = collection.aggregate(pipeline)
    result = await cursor.to_list(length=1)
    if not result:
        return {"tokens": 0, "requests": 0}
    return {"tokens": result[0]["tokens"], "requests": result[0]["requests"]}
 
 
async def get_usage_grouped(since: datetime, group_field: str) -> list[dict]:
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
    collection = TokenUsageDocument.get_pymongo_collection()
    cursor = collection.aggregate(pipeline)
    return [
        {"name": doc["_id"], "tokens": doc["tokens"], "requests": doc["requests"]}
        async for doc in cursor
    ]
 
 
async def get_recent_usage_logs(limit: int = 25) -> list[dict]:
    """Most recent individual requests, newest first, for a raw activity table."""
    docs = await TokenUsageDocument.find_all().sort("-timestamp").limit(limit).to_list()
    return [doc.model_dump(exclude={"id"}) for doc in docs]
