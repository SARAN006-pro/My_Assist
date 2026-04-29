"""
Supabase Client Integration (Optional)
"""

try:
    from supabase import create_client, Client
    HAS_SUPABASE = True
except ImportError:
    HAS_SUPABASE = False
    Client = None

from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)

supabase: Client = None


async def init_supabase():
    """Initialize Supabase client."""
    global supabase

    if not HAS_SUPABASE:
        logger.warning("Supabase not installed, using local storage only")
        return

    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        logger.warning("Supabase not configured, using local storage only")
        return

    try:
        supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
        logger.info("Supabase client initialized")
    except Exception as e:
        logger.error("Failed to initialize Supabase", error=str(e))
        supabase = None


async def close_supabase():
    """Close Supabase connections."""
    global supabase
    if supabase:
        # Supabase client doesn't need explicit close
        supabase = None


def get_supabase() -> Client:
    """Get Supabase client instance."""
    return supabase
