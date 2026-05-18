import sqlite3

from ..config import DB_PATH
from .database import get_connection
from .utils import normalize_title


class RejectedRepository:
    """CRUD for the rejected_recommendations table."""

    def __init__(self) -> None:
        self._ensure_table()

    def _connect(self) -> sqlite3.Connection:
        return get_connection(DB_PATH)

    def _ensure_table(self) -> None:
        """Create the rejected_recommendations table if it doesn't exist."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS rejected_recommendations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    youtube_id TEXT NOT NULL UNIQUE,
                    lastfm_mbid TEXT,
                    artist TEXT NOT NULL,
                    title TEXT NOT NULL,
                    rejected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def add(self, youtube_id: str, artist: str, title: str, lastfm_mbid: str | None = None) -> bool:
        """Insert a rejected song. Returns True if newly inserted."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR IGNORE INTO rejected_recommendations (youtube_id, lastfm_mbid, artist, title)
                VALUES (?, ?, ?, ?)
                """,
                (youtube_id, lastfm_mbid, artist, title),
            )
            conn.commit()
            return cursor.rowcount > 0

    def remove(self, youtube_id: str) -> bool:
        """Delete a rejected song by youtube_id. Returns True if deleted."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM rejected_recommendations WHERE youtube_id = ?",
                (youtube_id,),
            )
            deleted = cursor.rowcount > 0
            conn.commit()
            return deleted

    def is_rejected(self, youtube_id: str | None = None, lastfm_mbid: str | None = None, artist: str | None = None, title: str | None = None) -> bool:
        """Check if a song is rejected by youtube_id, mbid, or normalized artist|title."""
        with self._connect() as conn:
            cursor = conn.cursor()

            if youtube_id is not None:
                cursor.execute(
                    "SELECT 1 FROM rejected_recommendations WHERE youtube_id = ?",
                    (youtube_id,),
                )
                if cursor.fetchone() is not None:
                    return True

            if lastfm_mbid is not None:
                cursor.execute(
                    "SELECT 1 FROM rejected_recommendations WHERE lastfm_mbid = ?",
                    (lastfm_mbid,),
                )
                if cursor.fetchone() is not None:
                    return True

            if artist is not None and title is not None:
                norm_key = f"{normalize_title(artist)}|{normalize_title(title)}"
                cursor.execute(
                    "SELECT artist, title FROM rejected_recommendations"
                )
                for row in cursor.fetchall():
                    db_key = f"{normalize_title(row[0])}|{normalize_title(row[1])}"
                    if db_key == norm_key:
                        return True

            return False

    def list_all(self) -> list[dict]:
        """Return all rejected songs ordered by rejected_at DESC."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT youtube_id, lastfm_mbid, artist, title, rejected_at FROM rejected_recommendations ORDER BY rejected_at DESC"
            )
            rows = cursor.fetchall()
            return [
                {
                    "youtube_id": row[0],
                    "lastfm_mbid": row[1],
                    "artist": row[2],
                    "title": row[3],
                    "rejected_at": row[4],
                }
                for row in rows
            ]

    def get_all_rejected_keys(self) -> dict:
        """Return sets of youtube_ids, non-null mbids, and normalized artist|title pairs."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT youtube_id, lastfm_mbid, artist, title FROM rejected_recommendations"
            )
            rows = cursor.fetchall()

            youtube_ids: set[str] = set()
            mbids: set[str] = set()
            artist_title_pairs: set[str] = set()

            for row in rows:
                youtube_ids.add(row[0])
                if row[1] is not None:
                    mbids.add(row[1])
                artist_title_pairs.add(f"{normalize_title(row[2])}|{normalize_title(row[3])}")

            return {
                "youtube_ids": youtube_ids,
                "mbids": mbids,
                "artist_title_pairs": artist_title_pairs,
            }
