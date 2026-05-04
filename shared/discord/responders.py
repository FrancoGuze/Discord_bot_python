from __future__ import annotations

from discord import Interaction


async def send_interaction_message(interaction: Interaction, content: str, ephemeral: bool = False):
    if interaction.response.is_done():
        await interaction.followup.send(content, ephemeral=ephemeral)
    else:
        await interaction.response.send_message(content, ephemeral=ephemeral)
