"""
Authentication utilities
"""

from typing import Optional
from fastapi import HTTPException, status

# Simple mock auth for MVP - replace with real Supabase auth in production


async def get_current_user() -> str:
    """
    Get current user ID from request.
    For MVP, returns a default user. Replace with real auth.
    """
    # In production, this would extract user from JWT token
    # For MVP, return a default user
    return "default_user"


def require_auth(user_id: Optional[str] = None) -> str:
    """Require authentication."""
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
        )
    return user_id
