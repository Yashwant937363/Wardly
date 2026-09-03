from fastapi import  Request
from fastapi.responses import JSONResponse

from app.services.redis_client import check_redis_connection


REDIS_CHECK_PATHS = {
    "/api/item/upload",
}

async def redis_middleware(request: Request, call_next):
    print("Middleware hit")

    if request.url.path in REDIS_CHECK_PATHS:
        if not await check_redis_connection():
            return JSONResponse(
                status_code=503,
                content={"message": "service is unavailable. try again after some time."},
            )

    return await call_next(request)