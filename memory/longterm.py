"""
memory/longterm.py — Long-term memory backed by SQLite.

Persists: tasks, responses, tools used, timestamps.
On recall, performs keyword-based fuzzy search for relevant prior context.

Upgrade path: replace keyword search with vector embeddings
(e.g., sentence-transformers + FAISS) for semantic retrieval.
"""

from __future__ import annotations
import sqlite3
import json
from datetime import datetime
from pathlib import Path
from config import cfg


class LongTermMemory:
    """
    SQLite-backed persistent memory across JARVIS sessions.
    
    Schema:
        interactions(id, timestamp, task, response, tools_used, tags)
        facts(id, timestamp, key, value)   ← user-defined persistent facts
    """

    def __init__(self) -> None:
        self._db_path = cfg.MEMORY_DIR / "jarvis_memory.db"
        self._init_db()

    def store(self, task: str, response: str, tools_used: list[str]) -> None:
        """Save a completed interaction to long-term memory."""
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO interactions (timestamp, task, response, tools_used) VALUES (?,?,?,?)",
                (
                    datetime.now().isoformat(),
                    task,
                    response,
                    json.dumps(tools_used),
                ),
            )

    def recall(self, query: str, max_results: int = 3) -> str:
        """
        Search prior interactions relevant to the current query.
        
        Returns a formatted string for injection into the system prompt,
        or empty string if nothing relevant found.
        """
        # Simple keyword overlap — replace with embedding search for v2
        query_words = set(query.lower().split())
        stop_words = {"the", "a", "an", "is", "in", "on", "at", "to", "for",
                      "of", "and", "or", "it", "my", "me", "can", "please"}
        keywords = query_words - stop_words

        if len(keywords) < 2:
            return ""

        with self._conn() as conn:
            rows = conn.execute(
                "SELECT task, response, tools_used, timestamp FROM interactions ORDER BY id DESC LIMIT 50"
            ).fetchall()

        scored = []
        for task, response, tools_json, ts in rows:
            task_words = set(task.lower().split())
            overlap = len(keywords & task_words)
            if overlap >= 2:
                scored.append((overlap, task, response, tools_json, ts))

        scored.sort(key=lambda x: x[0], reverse=True)
        if not scored:
            return ""

        lines = ["Relevant prior interactions:"]
        for _, task, response, tools_json, ts in scored[:max_results]:
            tools = json.loads(tools_json or "[]")
            tools_str = ", ".join(tools) if tools else "none"
            lines.append(
                f"[{ts[:10]}] Task: {task}\n"
                f"  Response: {response[:200]}{'…' if len(response)>200 else ''}\n"
                f"  Tools used: {tools_str}"
            )
        return "\n\n".join(lines)

    def store_fact(self, key: str, value: str) -> None:
        """Store a user-defined persistent fact (e.g. 'my work folder = D:\\Work')."""
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO facts (timestamp, key, value) VALUES (?,?,?)",
                (datetime.now().isoformat(), key.lower(), value),
            )

    def get_fact(self, key: str) -> str | None:
        """Retrieve a stored fact by key."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT value FROM facts WHERE key=?", (key.lower(),)
            ).fetchone()
        return row[0] if row else None

    def all_facts(self) -> dict[str, str]:
        """Return all stored facts as a dict."""
        with self._conn() as conn:
            rows = conn.execute("SELECT key, value FROM facts").fetchall()
        return dict(rows)

    def clear_history(self) -> None:
        """Erase all interaction history (keeps facts)."""
        with self._conn() as conn:
            conn.execute("DELETE FROM interactions")

    # ── Private ───────────────────────────────────────────────────────────────

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self._db_path)

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS interactions (
                    id         INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp  TEXT NOT NULL,
                    task       TEXT NOT NULL,
                    response   TEXT NOT NULL,
                    tools_used TEXT
                );
                CREATE TABLE IF NOT EXISTS facts (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    key       TEXT NOT NULL UNIQUE,
                    value     TEXT NOT NULL
                );
            """)
