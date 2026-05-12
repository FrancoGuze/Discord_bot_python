from __future__ import annotations

import discord

from ..domain.state import PlayerState


class PlayerMessagePublisher:
    async def publish_player_message(
        self,
        state: PlayerState,
        channel,
        embed: discord.Embed,
        view: discord.ui.View,
    ):
        previous_message = state.player_message
        state.player_message = await channel.send(embed=embed, view=view)

        if not previous_message:
            return

        try:
            await previous_message.delete()
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            pass
