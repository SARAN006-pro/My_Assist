"""
Database Models and Setup
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
from typing import Generator

from app.core.config import settings

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    email = Column(String, unique=True, index=True)
    name = Column(String)
    preferences = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_seen = Column(DateTime)
    is_active = Column(Boolean, default=True)


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True)
    user_id = Column(String, index=True)
    title = Column(String, default="New Conversation")
    context = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_archived = Column(Boolean, default=False)


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True)
    conversation_id = Column(String, index=True)
    role = Column(String)  # user, assistant, system
    content = Column(Text)
    meta = Column(JSON, default={})
    intent = Column(JSON)
    confidence = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)


class KnowledgeEntry(Base):
    __tablename__ = "knowledge_entries"

    id = Column(String, primary_key=True)
    user_id = Column(String, index=True)
    content = Column(Text)
    embedding = Column(JSON)
    meta = Column(JSON, default={})
    source = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class ToolUsage(Base):
    __tablename__ = "tool_usage"

    id = Column(String, primary_key=True)
    user_id = Column(String, index=True)
    tool_name = Column(String)
    input_data = Column(JSON)
    output_data = Column(JSON)
    success = Column(Boolean)
    duration_ms = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)


class UserFeedback(Base):
    __tablename__ = "user_feedback"

    id = Column(String, primary_key=True)
    user_id = Column(String, index=True)
    message_id = Column(String)
    feedback_type = Column(String)  # thumbs_up, thumbs_down, correction
    content = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


# Database setup
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """Dependency for database sessions."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def init_db():
    """Initialize database tables."""
    Base.metadata.create_all(bind=engine)


async def close_db():
    """Close database connections."""
    engine.dispose()
