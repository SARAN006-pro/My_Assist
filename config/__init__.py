"""
config/__init__.py — Centralised configuration loader.

All settings read once at startup from environment / .env file.
Every other module imports from here — no scattered os.environ calls.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root (one level up from config/)
_ROOT = Path(__file__).parent.parent
load_dotenv(_ROOT / ".env")


class Config:
    # ── Groq API (primary provider) ───────────────────────────────────────────
    # Groq: https://console.groq.com — fast, free tier available
    GROQ_API_KEY: str   = os.environ.get("GROQ_API_KEY", "")
    GROQ_MODEL: str     = os.environ.get("GROQ_MODEL", "llama-3.1-8b-instant")

    # ── Voice / TTS ──────────────────────────────────────────────────────────
    ELEVENLABS_API_KEY: str = os.environ.get("ELEVENLABS_API_KEY", "")
    ELEVENLABS_VOICE_ID: str= os.environ.get("ELEVENLABS_VOICE_ID", "")

    # ── Identity ─────────────────────────────────────────────────────────────
    NAME: str       = os.environ.get("JARVIS_NAME", "JARVIS")
    WAKE_WORD: str  = os.environ.get("JARVIS_WAKE_WORD", "hey jarvis")

    # ── Model / generation ───────────────────────────────────────────────────
    MAX_TOKENS: int     = int(os.environ.get("JARVIS_MAX_TOKENS", "4096"))
    MAX_ITERATIONS: int = int(os.environ.get("JARVIS_MAX_ITERATIONS", "12"))

    # ── Voice output (pyttsx3 — no API needed) ───────────────────────────────
    VOICE_RATE: int    = int(os.environ.get("JARVIS_VOICE_RATE", "175"))
    VOICE_VOLUME: float= float(os.environ.get("JARVIS_VOICE_VOLUME", "0.95"))
    USE_ELEVENLABS: bool = bool(ELEVENLABS_API_KEY)

    # ── Paths ───────────────────────────────────────────────────────────────
    ROOT: Path          = _ROOT
    OUTPUTS_DIR: Path   = _ROOT / "outputs"
    LOGS_DIR: Path      = _ROOT / "logs"
    MEMORY_DIR: Path    = _ROOT / "memory"

    @classmethod
    def validate(cls) -> None:
        """Raise on critical missing config."""
        if not cls.GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is not set.\n"
                "Copy .env.example → .env and add your key."
            )
        # Ensure dirs exist
        for d in (cls.OUTPUTS_DIR, cls.LOGS_DIR, cls.MEMORY_DIR):
            d.mkdir(parents=True, exist_ok=True)


cfg = Config()