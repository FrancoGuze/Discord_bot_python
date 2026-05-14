"""Last.fm domain types for recommendation engine.

These types model the data flowing between services:
- LastFmTrack: a track returned by Last.fm similarity/search endpoints
- LastFmArtist: an artist returned by Last.fm similarity endpoints
- AITagExtraction: structured output from the AI model — genre/mood tags, NOT song titles

Design notes:
- `source` in LastFmTrack tracks which API method produced this track,
  enabling transparent cascade debugging.
- `match` is the similarity score (0-1) from Last.fm; not all endpoints
  provide it, so it's Optional.
- AITagExtraction replaces the old "AI generates song titles" approach.
  The AI now tells us WHAT genres/moods to search for, and Last.fm provides
  the actual songs.
"""

from __future__ import annotations

from typing import Literal, TypedDict


class LastFmTrack(TypedDict):
    """A track returned by Last.fm similarity, top-tracks, or search endpoints.

    Only carries what we need to resolve audio on YouTube and display in Discord.
    The `source` field tracks which API method produced this track, useful for
    debugging the recommendation cascade.
    """

    title: str
    artist: str
    match: float | None
    mbid: str | None
    url: str
    source: Literal[
        "track_similar",
        "artist_similar",
        "artist_top",
        "tag_top",
        "search",
    ]


class LastFmArtist(TypedDict):
    """An artist returned by Last.fm artist.getSimilar endpoint."""

    name: str
    match: float | None
    mbid: str | None
    url: str


class AITagExtraction(TypedDict):
    """Structured output from AI model for Last.fm tag-based search.

    The AI analyzes user seed songs and extracts genre/mood categories
    that map directly to Last.fm tag endpoints. This replaces the previous
    approach where AI hallucinated song titles — now AI only extracts tags,
    and Last.fm provides real tracks.
    """

    tags: list[str]
    mood: str | None