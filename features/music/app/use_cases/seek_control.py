from __future__ import annotations

from discord import Interaction

from ...domain.transport import SeekResult
from ...messages import (
    MSG_SEEK_BACKWARD,
    MSG_SEEK_FORWARD,
    MSG_SEEK_NO_DURATION,
    MSG_SEEK_NO_PLAYBACK,
    MSG_SEEK_SET,
)
from ..validators import validate_and_respond
from features.music import Music

class SeekControlUseCase:
    async def execute(
        self,
        cog:"Music",
        interaction: Interaction,
        direction: int = 0,
        position: float | None = None,
    ) -> tuple[bool, SeekResult]:
        """Seek within the current track via button (direction) or slash command (position).

        Args:
            direction: +1 for forward, -1 for backward, 0 for absolute position.
            position: Absolute position in seconds (used by slash command).
        """
        valid, vc = await validate_and_respond(interaction)
        if not valid:
            return False, SeekResult.UNAVAILABLE

        result = await cog.player.seek_track(
            vc,
            direction=direction,
            position=position,
        )

        if result == SeekResult.NO_DURATION:
            # No duration info — respond ephemeral, don't update embed
            await interaction.response.send_message(MSG_SEEK_NO_DURATION, ephemeral=True)
            return True, result

        if result == SeekResult.NO_ACTIVE_PLAYBACK:
            await interaction.response.send_message(MSG_SEEK_NO_PLAYBACK, ephemeral=True)
            return True, result

        if result == SeekResult.UNAVAILABLE:
            await interaction.response.send_message(MSG_SEEK_NO_PLAYBACK, ephemeral=True)
            return False, result

        # Build position string for feedback
        current_pos = cog.player.get_current_position()
        duration = cog.state.current_song.get("duration") if cog.state.current_song else None

        def _format_time(seconds: float) -> str:
            m, s = divmod(int(seconds), 60)
            return f"{m}:{s:02d}"

        if result == SeekResult.END_OF_TRACK:
            message = "Saltando a la siguiente canción"
        elif position is not None:
            message = MSG_SEEK_SET.format(
                position=_format_time(position),
            )
        elif direction > 0:
            pos_str = _format_time(current_pos) if current_pos is not None else "?"
            message = MSG_SEEK_FORWARD.format(seconds=10, position=pos_str)
        elif direction < 0:
            pos_str = _format_time(current_pos) if current_pos is not None else "?"
            message = MSG_SEEK_BACKWARD.format(seconds=10, position=pos_str)
        else:
            message = MSG_SEEK_NO_PLAYBACK

        # For seek results that update the player, we need to defer first
        # The player already updates the embed, so we just acknowledge
        try:
            await interaction.response.send_message(message, ephemeral=True)
        except Exception:
            pass

        return True, result