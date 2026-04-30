"""
Analytics Router - Real usage statistics from DB
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.auth import get_current_user
from app.core.database import get_db, Conversation, Message

router = APIRouter()


class UsageStats(BaseModel):
    total_conversations: int
    total_messages: int
    total_tokens: int
    total_cost: float
    usage_by_day: Dict[str, int]
    usage_by_intent: Dict[str, int]
    avg_response_time_ms: float


@router.get("/stats", response_model=UsageStats)
async def get_usage_stats(
    days: int = Query(default=7, ge=1, le=90),
    user_id: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)

    # Total conversations
    conv_result = await db.execute(
        select(func.count(Conversation.id)).where(
            Conversation.user_id == user_id,
            Conversation.created_at >= since,
        )
    )
    total_conversations = conv_result.scalar() or 0

    # Total messages + tokens + avg latency
    msg_result = await db.execute(
        select(
            func.count(Message.id),
            func.coalesce(func.sum(Message.tokens_used), 0),
            func.coalesce(func.avg(Message.latency_ms), 0.0),
        ).where(
            Message.user_id == user_id,
            Message.created_at >= since,
        )
    )
    total_messages, total_tokens, avg_latency = msg_result.one()

    # Rough cost estimate: ~$0.0001 per 1k tokens (Groq free tier)
    total_cost = round((total_tokens / 1000) * 0.0001, 6)

    # Usage by day (message count per day)
    day_result = await db.execute(
        select(
            func.date(Message.created_at).label("day"),
            func.count(Message.id).label("count"),
        )
        .where(Message.user_id == user_id, Message.created_at >= since)
        .group_by(func.date(Message.created_at))
    )
    usage_by_day = {str(row.day): row.count for row in day_result}

    # Intent distribution from stored intent JSON
    intent_result = await db.execute(
        select(Message.intent).where(
            Message.user_id == user_id,
            Message.role == "user",
            Message.created_at >= since,
            Message.intent.isnot(None),
        )
    )
    usage_by_intent: Dict[str, int] = {}
    for (intent_json,) in intent_result:
        if intent_json and isinstance(intent_json, dict):
            intent_type = intent_json.get("intent", "unknown")
            usage_by_intent[intent_type] = usage_by_intent.get(intent_type, 0) + 1

    return UsageStats(
        total_conversations=total_conversations,
        total_messages=total_messages,
        total_tokens=total_tokens,
        total_cost=total_cost,
        usage_by_day=usage_by_day,
        usage_by_intent=usage_by_intent,
        avg_response_time_ms=round(avg_latency, 2),
    )


@router.get("/dashboard")
async def get_dashboard(
    user_id: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    today = datetime.utcnow().date()
    week_ago = datetime.utcnow() - timedelta(days=7)

    # Today's stats
    today_convs = await db.execute(
        select(func.count(Conversation.id)).where(
            Conversation.user_id == user_id,
            func.date(Conversation.created_at) == today,
        )
    )
    today_msgs = await db.execute(
        select(func.count(Message.id)).where(
            Message.user_id == user_id,
            func.date(Message.created_at) == today,
        )
    )
    today_tokens = await db.execute(
        select(func.coalesce(func.sum(Message.tokens_used), 0)).where(
            Message.user_id == user_id,
            func.date(Message.created_at) == today,
        )
    )

    # Weekly usage (messages per day for last 7 days)
    weekly_result = await db.execute(
        select(
            func.date(Message.created_at).label("day"),
            func.count(Message.id).label("count"),
        )
        .where(Message.user_id == user_id, Message.created_at >= week_ago)
        .group_by(func.date(Message.created_at))
        .order_by(func.date(Message.created_at))
    )
    weekly_map = {str(row.day): row.count for row in weekly_result}
    weekly_usage = [
        weekly_map.get(str((datetime.utcnow() - timedelta(days=6 - i)).date()), 0)
        for i in range(7)
    ]

    return {
        "stats": {
            "today_conversations": today_convs.scalar() or 0,
            "today_messages": today_msgs.scalar() or 0,
            "today_tokens": today_tokens.scalar() or 0,
            "streak_days": 0,  # TODO: compute streak
        },
        "charts": {
            "weekly_usage": weekly_usage,
        },
    }


@router.get("/insights")
async def get_insights(user_id: str = Depends(get_current_user)):
    return [
        {
            "type": "tip",
            "title": "Getting Started",
            "description": "Start chatting to see your usage insights here.",
        }
    ]
