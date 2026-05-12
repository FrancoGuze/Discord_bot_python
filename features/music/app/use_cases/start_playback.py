from __future__ import annotations

from discord import Interaction

from shared.discord.responders import send_interaction_message

from ...messages import MSG_BOT_STARTED, MSG_START_REQUIRES_VC
from ..validators import is_user_in_vc


class StartPlaybackUseCase:
    async def execute(self, cog, interaction: Interaction):
        cog.state.player_channel = interaction.channel
        vc = interaction.guild.voice_client
        user_check = is_user_in_vc(interaction)

        if not user_check["user_in_vc"]:
            await send_interaction_message(interaction, MSG_START_REQUIRES_VC, ephemeral=True)
            return False

        if not vc:
            vc = await cog.add_move_bot(user_check["channel"])

        await cog.player.play_current(vc, cog.player.build_player_embed, None)
        await send_interaction_message(interaction, MSG_BOT_STARTED, ephemeral=True)
        return True
