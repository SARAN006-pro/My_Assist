"""
API Core Configuration
"""

from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings."""

    # App
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"

    # CORS
    CORS_ORIGINS: List[str] = ["*"]

    # Groq
    GROQ_API_KEY: str = ""
    # Model context windows: llama-3.1-8b-instant=128k, llama-3.3-70b-versatile=128k, qwen/qwen3-32b=128k
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    # Max tokens for response — None means use model's full output limit
    GROQ_MAX_TOKENS: int = 32768

    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_SERVICE_KEY: str = ""

    # Database — set DATABASE_URL in Railway env vars to your Supabase PostgreSQL connection string
    # Format: postgresql+asyncpg://user:password@host:port/dbname
    DATABASE_URL: str = "sqlite+aiosqlite:///./jarvis.db"

    # Security — set a strong SECRET_KEY in Railway env vars
    SECRET_KEY: str = "change-me-in-production-use-a-long-random-string"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # Storage
    STORAGE_PATH: str = "./storage"
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100MB

    # Voice
    ELEVENLABS_API_KEY: str = ""

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # ignore unknown env vars like JARVIS_NAME


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
