from typing import Protocol, TypedDict

import discord

from .domain.state import MusicData, PlayerState
from .domain.transport import PauseResumeResult, TransportResult


class IsUserInVc(TypedDict):
    user_in_vc: bool
    channel: discord.abc.GuildChannel | None


class IsBotInVc(TypedDict):
    bot_in_vc: bool
    channel: discord.abc.GuildChannel | None


class PlayerServiceContract(Protocol):
    async def play_next(self, vc: discord.VoiceClient) -> TransportResult: ...
    async def play_prev(self, vc: discord.VoiceClient) -> TransportResult: ...
    def pause_resume_song(self, vc: discord.VoiceClient) -> PauseResumeResult: ...
