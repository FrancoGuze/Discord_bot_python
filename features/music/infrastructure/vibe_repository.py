"""Repository for user vibe preferences persisted in SQLite.

A vibe is a short text description of the user's musical taste
(max 100 chars) that gets appended to the AI prompt during Level 3
tag extraction. Stored per Discord user_id so different users in
the same guild can have different vibes.
"""

import sqlite3

from ..config import DB_PATH
from .database import get_connection


class VibeRepository:
    """CRUD for the user_vibes table."""

    def __init__(self) -> None:
        self._ensure_table()

    def _connect(self) -> sqlite3.Connection:
        return get_connection(DB_PATH)

    def _ensure_table(self) -> None:
        """Create the user_vibes table if it doesn't exist."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_vibes (
                    user_id INTEGER PRIMARY KEY,
                    vibe TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def set_vibe(self, user_id: int, vibe: str) -> None:
        """Insert or update the vibe for a given user."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO user_vibes (user_id, vibe, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id) DO UPDATE SET
                    vibe = excluded.vibe,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (user_id, vibe),
            )
            conn.commit()

    def get_vibe(self, user_id: int) -> str | None:
        """Return the vibe for a user, or None if not set."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT vibe FROM user_vibes WHERE user_id = ?",
                (user_id,),
            )
            row = cursor.fetchone()
            return row[0] if row else None

    def clear_vibe(self, user_id: int) -> bool:
        """Delete the vibe for a user. Returns True if a vibe was deleted."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM user_vibes WHERE user_id = ?",
                (user_id,),
            )
            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted