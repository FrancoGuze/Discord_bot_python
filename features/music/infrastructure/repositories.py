import sqlite3
import uuid

from features.music.config import DB_PATH
from features.music.domain.state import MusicData

from .database import get_connection

class PlaylistRepository:
    def __init__(self) -> None:
        # Garantizar schema al iniciar para evitar
        # OperationalError: no such table: playlists
        self.tables_creation()
    
    def _connect(self) -> sqlite3.Connection:
        return get_connection(DB_PATH)

    def _ensure_source_column(self, conn: sqlite3.Connection) -> None:
        """Garantiza que `playlist_songs.source` exista para compatibilidad hacia atrás."""
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(playlist_songs)")
        columns = {row[1] for row in cursor.fetchall()}

        if "source" not in columns:
            cursor.execute(
                "ALTER TABLE playlist_songs ADD COLUMN source TEXT NOT NULL DEFAULT 'user'"
            )
            conn.commit()
    
    def playlist_exists(self, name: str) -> bool:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM playlists WHERE name = ?",
                (name,)
            )
            return cursor.fetchone() is not None
    
    def save_playlist(self, name: str, queue: list[MusicData]) -> bool:
        """Guarda una playlist. Retorna False si ya existe o la queue está vacía."""
        if not queue:
            return False
        
        if self.playlist_exists(name):
            return False
        
        playlist_id = str(uuid.uuid4())
        
        with self._connect() as conn:
            self._ensure_source_column(conn)
            cursor = conn.cursor()
            
            cursor.execute(
                "INSERT INTO playlists (id, name) VALUES (?, ?)",
                (playlist_id, name)
            )
            
            songs_data = [
                (
                    playlist_id,
                    song["title"],
                    song["url"],
                    song.get("uploader"),
                    song.get("view_count"),
                    song.get("id"),
                    song.get("source", "user"),
                    position,
                )
                for position, song in enumerate(queue)
            ]
            
            cursor.executemany(
                """
                INSERT INTO playlist_songs 
                (playlist_id, title, url, uploader, view_count, youtube_id, source, position)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                songs_data
            )
            
            conn.commit()
        
        return True
    
    def load_playlist(self, name: str) -> list[MusicData] | None:
        """Carga una playlist. Retorna None si no existe."""
        with self._connect() as conn:
            self._ensure_source_column(conn)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id FROM playlists WHERE name = ?",
                (name,)
            )
            row = cursor.fetchone()
            
            if not row:
                return None
            
            playlist_id = row[0]
            
            cursor.execute(
                """
                SELECT title, url, uploader, view_count, youtube_id, source, position
                FROM playlist_songs
                WHERE playlist_id = ?
                ORDER BY position ASC
                """,
                (playlist_id,)
            )
            
            songs = [
                {
                    "internal_id": uuid.uuid4(),
                    "title": row[0],
                    "url": row[1],
                    "uploader": row[2] or "",
                    "view_count": row[3] or 0,
                    "id": row[4] or "",
                    "source": row[5] if row[5] in ("user", "ai") else "user",
                }
                for row in cursor.fetchall()
            ]
            
            return songs
    
    def delete_playlist(self, name: str) -> bool:
        """Elimina una playlist. Retorna False si no existe."""
        if not self.playlist_exists(name):
            return False
        
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM playlists WHERE name = ?",
                (name,)
            )
            conn.commit()
        
        return True
    
    def list_playlists(self) -> list[dict]:
        """Lista todas las playlists con nombre y fecha."""
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT name, created_at FROM playlists 
                ORDER BY created_at DESC
                """
            )
            
            return [
                {"name": row[0], "created_at": row[1]}
                for row in cursor.fetchall()
            ]
    
    def get_playlist_info(self, name: str) -> dict | None:
        """Retorna info de una playlist: nombre, cantidad de songs, fecha."""
        with self._connect() as conn:
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT id, name, created_at FROM playlists WHERE name = ?",
                (name,)
            )
            row = cursor.fetchone()
            
            if not row:
                return None
            
            playlist_id = row[0]
            
            cursor.execute(
                "SELECT COUNT(*) FROM playlist_songs WHERE playlist_id = ?",
                (playlist_id,)
            )
            songs_count = cursor.fetchone()[0]
            
            return {
                "name": row[1],
                "created_at": row[2],
                "songs_count": songs_count
            }
    
    def tables_creation(self):
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS playlists (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
            """)
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS playlist_songs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    playlist_id TEXT NOT NULL,

    title TEXT NOT NULL,
    url TEXT NOT NULL,
    uploader TEXT,
    view_count INTEGER,
    youtube_id TEXT,
    source TEXT NOT NULL DEFAULT 'user',

    position INTEGER NOT NULL,

    FOREIGN KEY (playlist_id)
        REFERENCES playlists(id)
        ON DELETE CASCADE
);
            """)
            conn.commit()
