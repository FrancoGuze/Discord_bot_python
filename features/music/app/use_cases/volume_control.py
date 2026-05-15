from __future__ import annotations

from discord import Interaction

from ...domain.transport import VolumeResult
from ...messages import (
    MSG_VOLUME_DOWN,
    MSG_VOLUME_MAX,
    MSG_VOLUME_MIN,
    MSG_VOLUME_NO_PLAYBACK,
    MSG_VOLUME_SET,
    MSG_VOLUME_UP,
)
from ..validators import validate_and_respond


class VolumeControlUseCase:
    async def execute(
        self,
        cog,
        interaction: Interaction,
        direction: int = 0,
        value: float | None = None,
    ) -> tuple[bool, str]:
        """Control volume via button (direction) or slash command (value).

        Args:
            direction: +1 for up, -1 for down, 0 for absolute set.
            value: Absolute volume 0.0–1.0 (used by slash command).
        """
        valid, vc = await validate_and_respond(interaction)
        if not valid:
            return False, None

        result = cog.player.set_volume(vc, direction=direction, value=value)

        result_message = {
            VolumeResult.INCREASED: MSG_VOLUME_UP.format(volume=int(cog.state.volume * 100)),
            VolumeResult.DECREASED: MSG_VOLUME_DOWN.format(volume=int(cog.state.volume * 100)),
            VolumeResult.SET: MSG_VOLUME_SET.format(volume=int(cog.state.volume * 100)),
            VolumeResult.ALREADY_MAX: MSG_VOLUME_MAX,
            VolumeResult.ALREADY_MIN: MSG_VOLUME_MIN,
            VolumeResult.IDLE: MSG_VOLUME_NO_PLAYBACK,
            VolumeResult.UNAVAILABLE: MSG_VOLUME_NO_PLAYBACK,
        }[result]

        # Update the player embed to reflect new volume
        from ...ui.views import PlayerView
        try:
            await interaction.response.edit_message(
                embed=cog.player.build_player_embed(),
                view=PlayerView(cog),
            )
        except Exception:
            await interaction.response.send_message(result_message, ephemeral=True)

        return True, result_message