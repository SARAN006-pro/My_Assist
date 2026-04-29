"""
JARVIS API - FastAPI Backend
Production-grade AI Assistant Backend with Groq + Supabase
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import structlog

from app.core.config import settings
from app.core.database import init_db, close_db
from app.core.supabase import init_supabase, close_supabase
from app.routers import chat, auth, sync, storage, analytics, voice

structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer(),
    ]
)

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    logger.info("Starting JARVIS API", version=settings.VERSION)
    await init_db()
    await init_supabase()
    logger.info("JARVIS API started successfully")
    yield
    # Shutdown
    logger.info("Shutting down JARVIS API")
    await close_supabase()
    await close_db()
    logger.info("JARVIS API shutdown complete")


app = FastAPI(
    title="JARVIS AI Assistant API",
    description="Production-grade AI Assistant Backend",
    version=settings.VERSION,
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat.router, prefix="/api/v1/chat", tags=["chat"])
app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(sync.router, prefix="/api/v1/sync", tags=["sync"])
app.include_router(storage.router, prefix="/api/v1/storage", tags=["storage"])
app.include_router(analytics.router, prefix="/api/v1/analytics", tags=["analytics"])
app.include_router(voice.router, prefix="/api/v1/voice", tags=["voice"])


@app.get("/")
async def root():
    return {"status": "online", "service": "JARVIS API", "version": settings.VERSION}


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "database": "connected",
        "supabase": "connected",
    }


@app.get("/api/v1/models")
async def list_models():
    """List available LLM models."""
    return {
        "models": [
            {"id": "llama-3.1-8b-instant", "provider": "groq", "speed": "fastest", "cost": "lowest"},
            {"id": "llama-3.3-70b-versatile", "provider": "groq", "speed": "medium", "cost": "medium"},
            {"id": "qwen/qwen3-32b", "provider": "groq", "speed": "fast", "cost": "low"},
            {"id": "gpt-4o-mini", "provider": "openai", "speed": "fast", "cost": "low"},
            {"id": "claude-sonnet-4-6", "provider": "anthropic", "speed": "medium", "cost": "medium"},
        ]
    }
