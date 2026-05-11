from __future__ import annotations

from dataclasses import dataclass, field
from typing import TypedDict, Protocol, Literal
import uuid
import asyncio
from enum import Enum

import discord


class MusicData(TypedDict):
    internal_id: uuid.UUID
    title: str
    url: str
    uploader: str
    view_count: int
    id: str
    source: Literal["user", "ai"]


class IsUserInVc(TypedDict):
    user_in_vc: bool
    channel: discord.abc.GuildChannel | None


class IsBotInVc(TypedDict):
    bot_in_vc: bool
    channel: discord.abc.GuildChannel | None


class NextSongInQueue(TypedDict):
    internal_id: uuid.UUID
    url: str


class PauseResumeResult(str, Enum):
    PAUSED = "paused"
    RESUMED = "resumed"
    IDLE = "idle"
    UNAVAILABLE = "unavailable"


class TransportResult(str, Enum):
    ADVANCED = "advanced"
    REWOUND = "rewound"
    NO_ACTIVE_PLAYBACK = "no_active_playback"
    UNAVAILABLE = "unavailable"


class PlayerServiceContract(Protocol):
    async def play_next(self, vc: discord.VoiceClient) -> TransportResult: ...
    async def play_prev(self, vc: discord.VoiceClient) -> TransportResult: ...
    def pause_resume_song(self, vc: discord.VoiceClient) -> PauseResumeResult: ...


@dataclass
class PlayerState:
    main_queue: list[MusicData] = field(default_factory=list)
    queue: list[MusicData] = field(default_factory=list)
    current_index: int = 0
    current_song: MusicData | None = None  # Canción reproduciéndose actualmente
    is_skipping: bool = False  # Flag para evitar doble avance en skip
    loop: bool = False
    shuffle: bool = False
    next_song_in_queue: NextSongInQueue | None = None
    player_message: discord.Message | None = None
    player_channel: discord.abc.Messageable | None = None
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    generate_ai_recommendations: bool = False  # Flag para activar recomendaciones IA
