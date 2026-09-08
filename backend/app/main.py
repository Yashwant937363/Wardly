"""
FastAPI backend for wardrobe item upload + outfit suggestions.

Run with:
    uv run --env-file .env uvicorn main:app --reload
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.items import router as item_router
from app.api.suggestions import router as suggestions_router
from app.api.dashboard import router as dashboard_router
from app.api.auth import router as auth_router
from app.api.agent import router as agent_router

from app.middlewares.redis_middleware import redis_middleware
from app.services.mongo_client import close_db, init_db, _mongo_safe
from app.models.wardrobe_schema import WardrobeItemDocument
from app.services.fashion_clip import _load_fashion_clip_tokenizer, _load_fashion_clip
from app.services.redis_client import close_redis
from app.services.rembg_service import _load_rembg_model
from app.services.cloudinary_client import _cloudinary_configured
from app.services.key_manager import init_on_startup

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Server starting...")
    await init_db()
    model, _ = _load_fashion_clip()
    if model is not None:
        print("Fashion Clip Model Loaded")
    tokenizer = _load_fashion_clip_tokenizer()
    if tokenizer is not None:
        print("Fashion Tokenizer Model Loaded")
    session = _load_rembg_model()
    if session is not None:
        print("RemBG Model Loaded")
    _cloudinary_configured()
    await init_on_startup()
    yield
    await close_redis()
    await close_db()
    print("Server shutting down...")


app = FastAPI(title="Wardly API", lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.middleware("http")(redis_middleware)

@app.get("/api/items")
async def get_all_items():
    try:
        items = await WardrobeItemDocument.find_all().to_list()
        return [_mongo_safe(item.model_dump(by_alias=True, mode="json")) for item in items]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

app.include_router(item_router, prefix="/api")
app.include_router(suggestions_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(agent_router, prefix="/api")

app.mount("/", StaticFiles(directory="app/static", html=True), name="static")