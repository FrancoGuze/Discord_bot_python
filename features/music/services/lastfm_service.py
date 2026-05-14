"""Last.fm API client with caching, retry, and resilience patterns.

This service encapsulates all communication with the Last.fm API.
It provides:
- In-memory TTL cache to avoid redundant API calls
- Exponential backoff retry for transient errors (5xx, code 11=offline)
- Graceful rate-limit handling (code 29=no retry, return empty)
- Configurable timeout per request
- Structured logging for all API calls, errors, and cache operations

Design notes:
- Uses aiohttp for true async HTTP (no thread blocking)
- Lazy session initialization — created on first request
- All public methods return typed domain objects (LastFmTrack, LastFmArtist)
- Empty results are normal (e.g. niche tracks) — callers handle cascade logic
- Configuration is loaded from config.py defaults, overridable per instance
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from typing import Any

import aiohttp
from cachetools import TTLCache

from ..config import (
    LASTFM_API_KEY,
    LASTFM_BASE_URL,
    LASTFM_CACHE_MAXSIZE,
    LASTFM_CACHE_TTL,
    LASTFM_MAX_RETRIES,
    LASTFM_REQUEST_TIMEOUT,
    LASTFM_RETRY_BACKOFF,
)
from ..domain.lastfm import LastFmArtist, LastFmTrack

# ── Last.fm API error codes ──────────────────────────────────────
ERROR_INVALID_API_KEY = 2
ERROR_SERVICE_OFFLINE = 11
ERROR_RATE_LIMIT_EXCEEDED = 29


class LastFmServiceError(Exception):
    """Raised when Last.fm returns an unrecoverable error."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Last.fm error {code}: {message}")


class LastFmService:
    """Async client for the Last.fm API with cache and resilience."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: int | None = None,
        max_retries: int | None = None,
        retry_backoff: float | None = None,
        cache_ttl: int | None = None,
        cache_maxsize: int | None = None,
    ):
        effective_api_key = api_key or LASTFM_API_KEY
        if not effective_api_key:
            print("[LASTFM_SERVICE] WARNING: api_key is empty — all API calls will return empty results")

        self._api_key = effective_api_key
        self._base_url = base_url or LASTFM_BASE_URL
        self._timeout = aiohttp.ClientTimeout(total=timeout or LASTFM_REQUEST_TIMEOUT)
        self._max_retries = max_retries or LASTFM_MAX_RETRIES
        self._retry_backoff = retry_backoff or LASTFM_RETRY_BACKOFF
        self._cache: TTLCache[str, Any] = TTLCache(
            maxsize=cache_maxsize or LASTFM_CACHE_MAXSIZE,
            ttl=cache_ttl or LASTFM_CACHE_TTL,
        )
        self._session: aiohttp.ClientSession | None = None

    # ── Session lifecycle ────────────────────────────────────────

    async def _get_session(self) -> aiohttp.ClientSession:
        """Lazy init — session is created on first request."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(timeout=self._timeout)
        return self._session

    async def close(self) -> None:
        """Close the aiohttp session. Call on bot shutdown."""
        if self._session and not self._session.closed:
            await self._session.close()
            print("[LASTFM_SERVICE] Session closed")

    # ── Cache helpers ────────────────────────────────────────────

    def _cache_key(self, method: str, **params: Any) -> str:
        """Create a deterministic cache key from method + sorted params."""
        serialized = json.dumps(params, sort_keys=True, default=str)
        return f"{method}:{hashlib.md5(serialized.encode()).hexdigest()}"

    def _get_cached(self, key: str) -> Any | None:
        """Return cached result or None."""
        try:
            result = self._cache.get(key)
            if result is not None:
                print(f"[LASTFM_SERVICE] Cache HIT: {key}")
                return result
            print(f"[LASTFM_SERVICE] Cache MISS: {key}")
            return None
        except Exception:
            return None

    def _set_cached(self, key: str, value: Any) -> None:
        """Store result in cache."""
        try:
            self._cache[key] = value
        except Exception:
            pass  # Cache failures are non-fatal

    # ── Core HTTP request with retry ─────────────────────────────

    async def _request(self, method: str, **params: Any) -> dict | None:
        """
        Send a GET request to Last.fm with retry and error handling.

        Returns:
            - Parsed JSON dict on success
            - None on expected empty results or rate-limit
        Raises:
            - LastFmServiceError on unrecoverable errors
        """
        if not self._api_key:
            print("[LASTFM_SERVICE] Skip: no API key configured")
            return None

        request_params = {
            "method": method,
            "api_key": self._api_key,
            "format": "json",
            **params,
        }

        cache_key = self._cache_key(method, **params)
        cached = self._get_cached(cache_key)
        if cached is not None:
            return cached

        session = await self._get_session()

        for attempt in range(1, self._max_retries + 1):
            try:
                print(f"[LASTFM_SERVICE] Request: method={method}, attempt={attempt}/{self._max_retries}")
                async with session.get(self._base_url, params=request_params) as response:
                    # ── Handle HTTP-level errors ────────────────
                    if response.status >= 500:
                        # 5xx — server error, retryable
                        body = await response.text()
                        print(
                            f"[LASTFM_SERVICE] HTTP {response.status} (attempt {attempt}): "
                            f"{body[:200]}"
                        )
                        if attempt < self._max_retries:
                            wait = self._retry_backoff * (2 ** (attempt - 1))
                            print(f"[LASTFM_SERVICE] Retrying in {wait:.1f}s...")
                            await asyncio.sleep(wait)
                        continue

                    if response.status != 200:
                        body = await response.text()
                        print(f"[LASTFM_SERVICE] HTTP {response.status}: {body[:200]}")
                        return None

                    data = await response.json()

                    # ── Handle Last.fm API-level errors ──────────
                    if "error" in data:
                        error_code = data["error"]
                        error_msg = data.get("message", "Unknown error")

                        if error_code == ERROR_RATE_LIMIT_EXCEEDED:
                            # 29 — rate limit, do NOT retry
                            print(f"[LASTFM_SERVICE] Rate limit hit (code 29): {error_msg}")
                            return None

                        if error_code == ERROR_SERVICE_OFFLINE:
                            # 11 — service offline, retryable
                            print(
                                f"[LASTFM_SERVICE] Service offline (code 11, attempt {attempt}): "
                                f"{error_msg}"
                            )
                            if attempt < self._max_retries:
                                wait = self._retry_backoff * (2 ** (attempt - 1))
                                print(f"[LASTFM_SERVICE] Retrying in {wait:.1f}s...")
                                await asyncio.sleep(wait)
                            continue

                        if error_code == ERROR_INVALID_API_KEY:
                            print(f"[LASTFM_SERVICE] Invalid API key (code 2): {error_msg}")
                            return None

                        # Other API errors — don't retry
                        print(f"[LASTFM_SERVICE] API error {error_code}: {error_msg}")
                        return None

                    # ── Success ─────────────────────────────────
                    self._set_cached(cache_key, data)
                    return data

            except asyncio.TimeoutError:
                print(f"[LASTFM_SERVICE] Timeout (attempt {attempt}/{self._max_retries})")
                if attempt < self._max_retries:
                    wait = self._retry_backoff * (2 ** (attempt - 1))
                    print(f"[LASTFM_SERVICE] Retrying in {wait:.1f}s...")
                    await asyncio.sleep(wait)
                continue

            except aiohttp.ClientError as e:
                print(f"[LASTFM_SERVICE] Connection error (attempt {attempt}): {e}")
                if attempt < self._max_retries:
                    wait = self._retry_backoff * (2 ** (attempt - 1))
                    await asyncio.sleep(wait)
                continue

            except Exception as e:
                print(f"[LASTFM_SERVICE] Unexpected error (attempt {attempt}): {e}")
                if attempt < self._max_retries:
                    wait = self._retry_backoff * (2 ** (attempt - 1))
                    await asyncio.sleep(wait)
                continue

        # All retries exhausted
        print(f"[LASTFM_SERVICE] All {self._max_retries} attempts failed for method={method}")
        return None

    # ── Response parsers ─────────────────────────────────────────

    @staticmethod
    def _parse_track(track_data: dict, source: str) -> LastFmTrack | None:
        """
        Parse a single track dict from any Last.fm response into LastFmTrack.

        Handles the inconsistent field names across endpoints:
        - track.getSimilar: .name, .artist.name, .match
        - artist.getTopTracks: .name, .artist.name, .playcount (no match)
        - tag.getTopTracks: .name, .artist.name (no match)
        - track.search: .name, .artist (string or {"#text": ..., "mbid": ...})
        """
        try:
            title = track_data.get("name", "").strip()
            if not title:
                return None

            # Artist field varies across endpoints
            artist_raw = track_data.get("artist", "")
            if isinstance(artist_raw, dict):
                # .artist.name or .artist.#text
                artist = artist_raw.get("name") or artist_raw.get("#text", "")
            else:
                artist = str(artist_raw)
            artist = artist.strip()
            if not artist:
                return None

            # Match score is optional (not present in top tracks or tag results)
            match_value = track_data.get("match")
            match_float = float(match_value) if match_value is not None else None

            # MBID is optional
            mbid = track_data.get("mbid") or None

            # URL is optional but useful
            url = track_data.get("url", "")

            return LastFmTrack(
                title=title,
                artist=artist,
                match=match_float,
                mbid=mbid,
                url=url,
                source=source,
            )
        except Exception as e:
            print(f"[LASTFM_SERVICE] Error parsing track: {e}")
            return None

    @staticmethod
    def _parse_artist(artist_data: dict) -> LastFmArtist | None:
        """Parse a single artist dict from artist.getSimilar into LastFmArtist."""
        try:
            name = artist_data.get("name", "").strip()
            if not name:
                return None

            match_value = artist_data.get("match")
            match_float = float(match_value) if match_value is not None else None

            mbid = artist_data.get("mbid") or None
            url = artist_data.get("url", "")

            return LastFmArtist(
                name=name,
                match=match_float,
                mbid=mbid,
                url=url,
            )
        except Exception as e:
            print(f"[LASTFM_SERVICE] Error parsing artist: {e}")
            return None

    # ── Public API methods ────────────────────────────────────────

    async def get_similar_tracks(
        self, artist: str, track: str, limit: int = 10
    ) -> list[LastFmTrack]:
        """
        Get tracks similar to a given track via track.getSimilar.

        Returns empty list if:
        - Track is not well-known (no similar tracks in Last.fm)
        - API returns an error
        - API key is missing
        """
        data = await self._request(
            "track.getsimilar",
            artist=artist,
            track=track,
            limit=str(limit),
        )
        if not data:
            return []

        similar = data.get("similartracks", {})
        raw_tracks = similar.get("track", [])

        # Last.fm can return a single dict instead of list when there's only one result
        if isinstance(raw_tracks, dict):
            raw_tracks = [raw_tracks]

        tracks: list[LastFmTrack] = []
        for raw in raw_tracks:
            parsed = self._parse_track(raw, source="track_similar")
            if parsed:
                tracks.append(parsed)

        print(f"[LASTFM_SERVICE] get_similar_tracks('{artist}', '{track}'): {len(tracks)} results")
        return tracks

    async def get_similar_artists(
        self, artist: str, limit: int = 10
    ) -> list[LastFmArtist]:
        """
        Get artists similar to a given artist via artist.getSimilar.

        Using MBID (MusicBrainz ID) improves result quality when available.
        """
        data = await self._request(
            "artist.getsimilar",
            artist=artist,
            limit=str(limit),
        )
        if not data:
            return []

        similar = data.get("similarartists", {})
        raw_artists = similar.get("artist", [])

        if isinstance(raw_artists, dict):
            raw_artists = [raw_artists]

        artists: list[LastFmArtist] = []
        for raw in raw_artists:
            parsed = self._parse_artist(raw)
            if parsed:
                artists.append(parsed)

        print(f"[LASTFM_SERVICE] get_similar_artists('{artist}'): {len(artists)} results")
        return artists

    async def get_artist_top_tracks(
        self, artist: str, limit: int = 10
    ) -> list[LastFmTrack]:
        """
        Get top tracks for a given artist via artist.getTopTracks.

        Returns tracks ordered by playcount. No match score available.
        """
        data = await self._request(
            "artist.gettoptracks",
            artist=artist,
            limit=str(limit),
        )
        if not data:
            return []

        top = data.get("toptracks", {})
        raw_tracks = top.get("track", [])

        if isinstance(raw_tracks, dict):
            raw_tracks = [raw_tracks]

        tracks: list[LastFmTrack] = []
        for raw in raw_tracks:
            parsed = self._parse_track(raw, source="artist_top")
            if parsed:
                tracks.append(parsed)

        print(f"[LASTFM_SERVICE] get_artist_top_tracks('{artist}'): {len(tracks)} results")
        return tracks

    async def get_top_tracks_by_tag(
        self, tag: str, limit: int = 10
    ) -> list[LastFmTrack]:
        """
        Get top tracks for a given tag (genre) via tag.getTopTracks.

        Returns tracks ordered by tag popularity. No match score available.
        """
        data = await self._request(
            "tag.gettoptracks",
            tag=tag,
            limit=str(limit),
        )
        if not data:
            return []

        tracks_container = data.get("tracks", {})
        raw_tracks = tracks_container.get("track", [])

        if isinstance(raw_tracks, dict):
            raw_tracks = [raw_tracks]

        tracks: list[LastFmTrack] = []
        for raw in raw_tracks:
            parsed = self._parse_track(raw, source="tag_top")
            if parsed:
                tracks.append(parsed)

        print(f"[LASTFM_SERVICE] get_top_tracks_by_tag('{tag}'): {len(tracks)} results")
        return tracks

    async def search_track(
        self, query: str, limit: int = 10
    ) -> list[LastFmTrack]:
        """
        Search for tracks by name via track.search.

        Useful as a final fallback when similarity endpoints return empty.
        Returns tracks ordered by relevance (listeners).
        """
        data = await self._request(
            "track.search",
            track=query,
            limit=str(limit),
        )
        if not data:
            return []

        results = data.get("results", {})
        trackmatches = results.get("trackmatches", {})
        raw_tracks = trackmatches.get("track", [])

        if isinstance(raw_tracks, dict):
            raw_tracks = [raw_tracks]

        tracks: list[LastFmTrack] = []
        for raw in raw_tracks:
            parsed = self._parse_track(raw, source="search")
            if parsed:
                tracks.append(parsed)

        print(f"[LASTFM_SERVICE] search_track('{query}'): {len(tracks)} results")
        return tracks

    async def get_top_tags(self, limit: int = 100) -> list[str]:
        """
        Get the most popular tags (genres) on Last.fm via tag.getTopTags.

        Returns a list of tag names ordered by popularity (most popular first).
        These tags are guaranteed to be valid Last.fm tag names, making them
        ideal for constraining AI tag extraction to real, searchable genres.

        Args:
            limit: Maximum number of tags to return (default: 100).
                   Higher limits increase prompt size but improve coverage.

        Returns:
            List of lowercase tag name strings, e.g. ["rock", "electronic", "alternative", ...]
            Returns empty list on error or empty API key.
        """
        data = await self._request(method="tag.getTopTags", limit=str(limit))
        if not data:
            print("[LASTFM_SERVICE] get_top_tags: request came empty")
            return []
        tags_list = []
        for tag in data.get("toptags", {}).get("tag", []):
            tag_name:str = tag.get('name',"")
            if not tag_name:
                continue
            tags_list.append(tag_name.lower())
        if not tags_list:
            print("[LASTFM_SERVICE] get_top_tags: no valid tags found")
            return []
        return tags_list
      
        