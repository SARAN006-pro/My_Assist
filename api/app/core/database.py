"""
Database - SQLAlchemy async setup for PostgreSQL (Supabase) and SQLite (local dev)

DATABASE_URL formats:
  Supabase direct:  postgresql+asyncpg://postgres:PASSWORD@db.PROJECT.supabase.co:5432/postgres
  Supabase pooler:  postgresql+asyncpg://postgres.PROJECT:PASSWORD@aws-0-REGION.pooler.supabase.com:6543/postgres
  Local SQLite:     sqlite+aiosqlite:///./jarvis.db
"""

from sqlalchemy import Column, String, Float, Boolean, DateTime, Text, JSON, Integer
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
from datetime import datetime
from typing import AsyncGenerator
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)
Base = declarative_base()


# ── Models ────────────────────────────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id            = Column(String, primary_key=True)
    email         = Column(String, unique=True, index=True, nullable=False)
    name          = Column(String, nullable=False)
    password_hash = Column(String, nullable=False, default="")
    preferences   = Column(JSON, default=dict)
    created_at    = Column(DateTime, default=datetime.utcnow)
    updated_at    = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_seen     = Column(DateTime, nullable=True)
    is_active     = Column(Boolean, default=True)


class Conversation(Base):
    __tablename__ = "conversations"

    id          = Column(String, primary_key=True)
    user_id     = Column(String, index=True, nullable=False)
    title       = Column(String, default="New Conversation")
    context     = Column(JSON, default=dict)
    created_at  = Column(DateTime, default=datetime.utcnow)
    updated_at  = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_archived = Column(Boolean, default=False)


class Message(Base):
    __tablename__ = "messages"

    id              = Column(String, primary_key=True)
    conversation_id = Column(String, index=True, nullable=False)
    user_id         = Column(String, index=True, nullable=False)
    role            = Column(String, nullable=False)   # user | assistant | system
    content         = Column(Text, nullable=False)
    meta            = Column(JSON, default=dict)
    intent          = Column(JSON, nullable=True)
    confidence      = Column(Float, default=0.0)
    tokens_used     = Column(Integer, default=0)
    latency_ms      = Column(Float, default=0.0)
    created_at      = Column(DateTime, default=datetime.utcnow)


class KnowledgeEntry(Base):
    __tablename__ = "knowledge_entries"

    id         = Column(String, primary_key=True)
    user_id    = Column(String, index=True, nullable=False)
    content    = Column(Text, nullable=False)
    embedding  = Column(JSON, nullable=True)
    meta       = Column(JSON, default=dict)
    source     = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class UserFeedback(Base):
    __tablename__ = "user_feedback"

    id            = Column(String, primary_key=True)
    user_id       = Column(String, index=True, nullable=False)
    message_id    = Column(String, nullable=True)
    feedback_type = Column(String, nullable=True)   # thumbs_up | thumbs_down | correction
    content       = Column(Text, nullable=True)
    created_at    = Column(DateTime, default=datetime.utcnow)


# ── Engine ────────────────────────────────────────────────────────────────────

def _build_engine():
    url = settings.DATABASE_URL
    is_sqlite = "sqlite" in url
    is_postgres = "postgresql" in url

    connect_args = {}
    engine_kwargs = {}

    if is_postgres:
        # NullPool: no persistent connections — safe for Railway/serverless
        engine_kwargs["poolclass"] = NullPool
        # Supabase requires SSL
        connect_args["ssl"] = "require"

    if is_sqlite:
        connect_args["check_same_thread"] = False

    return create_async_engine(
        url,
        echo=settings.DEBUG,
        connect_args=connect_args,
        **engine_kwargs,
    )


engine = _build_engine()
AsyncSessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


# ── Session dependency ────────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency — yields an async DB session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ── Lifecycle ─────────────────────────────────────────────────────────────────

async def init_db():
    """Create all tables if they don't exist. Safe to run on every startup."""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables ready", url=settings.DATABASE_URL.split("@")[-1])
    except Exception as e:
        logger.error("Database init failed", error=str(e))
        raise


async def close_db():
    await engine.dispose()
    logger.info("Database connection closed")
