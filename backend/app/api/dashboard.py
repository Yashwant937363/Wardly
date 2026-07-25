"""
Read-only endpoint(s) backing the token usage dashboard at /dashboard.html.
Everything here is a GET -- no writes happen from this router.
"""

import asyncio
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException

from app.services import key_manager, mongo_client

router = APIRouter()


def _build_overview() -> dict:
    now = datetime.now(timezone.utc)
    minute_ago = now - timedelta(seconds=mongo_client.MINUTE_WINDOW_SECONDS)
    day_ago = now - timedelta(seconds=mongo_client.DAY_WINDOW_SECONDS)

    tracked_models = mongo_client.get_tracked_models()
    all_keys = list(mongo_client.api_keys_collection.find({}, {"label": 1, "active": 1}))

    keys_payload = []
    for k in all_keys:
        model_usage = {}
        for model in tracked_models:
            usage = mongo_client.get_key_usage(k["label"], model)
            limits = key_manager.MODEL_LIMITS.get(model, {})
            model_usage[model] = {
                "minute": {
                    "tokens": usage["minute"]["tokens"],
                    "requests": usage["minute"]["requests"],
                    "tpm_limit": limits.get("tpm"),
                    "rpm_limit": limits.get("rpm"),
                },
                "day": {
                    "tokens": usage["day"]["tokens"],
                    "requests": usage["day"]["requests"],
                    "tpd_limit": limits.get("tpd"),
                    "rpd_limit": limits.get("rpd"),
                },
            }
        keys_payload.append(
            {"label": k["label"], "active": k.get("active", False), "models": model_usage}
        )

    return {
        "generated_at": now,
        "keys": keys_payload,
        "totals_today": mongo_client.get_usage_totals(day_ago),
        "totals_minute": mongo_client.get_usage_totals(minute_ago),
        "by_function_today": mongo_client.get_usage_grouped(day_ago, "function"),
        "by_model_today": mongo_client.get_usage_grouped(day_ago, "model"),
        "recent": mongo_client.get_recent_usage_logs(25),
    }


@router.get("/dashboard/overview")
async def dashboard_overview():
    """
    Single consolidated payload for the dashboard: live per-key/per-model
    minute+day counters against their limits, today's totals, breakdowns by
    function and model, and the most recent individual requests.
    Polled every 10s by app/static/dashboard.html.
    """
    try:
        return await asyncio.to_thread(_build_overview)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))