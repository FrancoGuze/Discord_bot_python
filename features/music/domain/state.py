from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Literal, TypedDict

import discord


class MusicData(TypedDict):
    internal_id: uuid.UUID
    title: str
    url: str
    uploader: str
    view_count: int
    duration: float | None
    id: str
    source: Literal["user", "ai"]


class NextSongInQueue(TypedDict):
    internal_id: uuid.UUID
    url: str


@dataclass
class PlayerState:
    main_queue: list[MusicData] = field(default_factory=list)
    queue: list[MusicData] = field(default_factory=list)
    current_index: int = 0
    current_song: MusicData | None = None
    is_skipping: bool = False
    loop: bool = False
    shuffle: bool = False
    next_song_in_queue: NextSongInQueue | None = None
    player_message: discord.Message | None = None
    player_channel: discord.abc.Messageable | None = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    generate_ai_recommendations: bool = False
    # Cache en memoria de vibes por usuario (persistido via VibeRepository)
    user_vibes: dict[int, str] = field(default_factory=dict)
    # Track controls
    volume: float = 0.5
    playback_start_time: float | None = None
    seek_offset: float = 0.0
