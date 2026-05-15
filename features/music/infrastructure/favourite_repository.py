import uuid

import sqlite3

from ..config import DB_PATH
from ..domain.state import MusicData
from .database import get_connection


class FavouriteRepository:
    """CRUD for the favourites table."""

    def __init__(self) -> None:
        self._ensure_table()

    def _connect(self) -> sqlite3.Connection:
        return get_connection(DB_PATH)

    def _ensure_table(self) -> None:
        """Create the favourites table if it doesn't exist."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS favourites (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL,
                    uploader TEXT,
                    view_count INTEGER,
                    youtube_id TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(youtube_id)
                )
            """)
            conn.commit()

    def add_favourite(self, song: MusicData) -> bool:
        """Insert a song into favourites. Returns False if already exists."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR IGNORE INTO favourites (title, url, uploader, view_count, youtube_id)
                VALUES (?, ?, ?, ?, ?)
                """,
                (song["title"], song["url"], song.get("uploader"), song.get("view_count"), song["id"]),
            )
            conn.commit()
            return cursor.rowcount > 0

    def remove_favourite(self, youtube_id: str) -> bool:
        """Delete a song from favourites by youtube_id. Returns True if deleted."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM favourites WHERE youtube_id = ?",
                (youtube_id,),
            )
            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted

    def is_favourited(self, youtube_id: str) -> bool:
        """Check if a song is in favourites."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM favourites WHERE youtube_id = ?",
                (youtube_id,),
            )
            return cursor.fetchone() is not None

    def list_favourites(self) -> list[MusicData]:
        """Return all favourites as MusicData list."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT title, url, uploader, view_count, youtube_id FROM favourites ORDER BY created_at DESC"
            )
            rows = cursor.fetchall()
            return [
                MusicData(
                    internal_id=uuid.uuid4(),
                    title=row[0],
                    url=row[1],
                    uploader=row[2] or "",
                    view_count=row[3] or 0,
                    duration=None,
                    id=row[4],
                    source="user",
                )
                for row in rows
            ]

    def favourite_count(self) -> int:
        """Return total count of favourites."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM favourites")
            return cursor.fetchone()[0]