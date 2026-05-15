from __future__ import annotations

import asyncio
import uuid

import yt_dlp

from ..domain.state import MusicData


class YoutubeService:
    def __init__(self):
        self.yt_multi_opts = {
            "quiet": True,
            "noplaylist": True,
            "extract_flat": True,
        }
        self.yt_single_opts = {
            "format": "bestaudio[ext=webm]/bestaudio/best",
            "quiet": True,
            "noplaylist": True,
            "retries": 3,
            "fragment_retries": 3,
            "http_headers": {"User-Agent": "Mozilla/5.0"},
            "js_runtimes": {"node": {"path": "/usr/bin/node"}},
            "cookiesfrombrowser": ("brave",),
        }

    async def search_youtube(self, query: str) -> list[MusicData]:
        def _search(search: str):
            with yt_dlp.YoutubeDL(self.yt_multi_opts) as ylp:
                return ylp.extract_info(f"ytsearch4:{search}", download=False)

        search_res = await asyncio.to_thread(_search, query)
        search_entries = [e for e in search_res.get("entries", []) if e]
        search_list: list[MusicData] = [
            {
                "internal_id": uuid.uuid4(),
                "title": video["title"][:99],
                "url": f"https://www.youtube.com/watch?v={video['id']}",
                "uploader": video["uploader"],
                "view_count": video["view_count"],
                "duration": video.get("duration"),
                "id": video["id"],
            }
            for video in search_entries
        ]
        search_list.sort(key=lambda x: x["view_count"] or 0, reverse=True)
        return search_list

    def get_audio_url(self, audio_url: str) -> tuple[str | None, float | None]:
        """Extract stream URL and duration from audio URL.

        Returns (stream_url, duration) tuple.
        duration is in seconds, or None if unavailable.
        """
        try:
            with yt_dlp.YoutubeDL(self.yt_single_opts) as ylp:
                stream = ylp.extract_info(audio_url, download=False)
                url = stream.get("url")
                duration = stream.get("duration")
                return url, duration
        except Exception:
            return None, None
