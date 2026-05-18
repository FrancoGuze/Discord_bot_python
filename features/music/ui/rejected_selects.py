from __future__ import annotations
from typing import TYPE_CHECKING

import discord
from discord import Interaction, SelectOption

from ..messages import MSG_REJECTED_UNBAN_SUCCESS, MSG_REJECTED_UNBAN_FAIL

if TYPE_CHECKING:
    from ..cog import Music


class RejectedRemoveSelect(discord.ui.Select):
    def __init__(self, cog: "Music", options_list):
        self.raw_list = options_list
        self.cog = cog
        parsed_options = [
            SelectOption(
                label=f"{song.get('artist', 'Unknown')} - {song.get('title', 'Unknown')}",
                value=str(i),
                description=f"Rechazada: {song.get('rejected_at', '')}",
            )
            for i, song in enumerate(options_list, start=0)
        ]
        super().__init__(placeholder="Elije la canción que quieres des-rechazar", min_values=1, max_values=1, options=parsed_options)

    async def callback(self, interaction: Interaction):
        print(f"[REJECTED_REMOVE_SELECT] Init")
        index = int(self.values[0])
        if index < 0 or index >= len(self.raw_list):
            print(f"[REJECTED_REMOVE_SELECT] Done: invalid index")
            return

        song = self.raw_list[index]
        youtube_id = song.get("youtube_id", "")
        removed = self.cog.rejected_repo.remove(youtube_id)

        if removed:
            description = MSG_REJECTED_UNBAN_SUCCESS.format(
                artist=song.get("artist", "Unknown"),
                title=song.get("title", "Unknown"),
            )
            embed = discord.Embed(title="✅ Canción des-rechazada", description=description, color=discord.Color.green())
            print(f"[REJECTED_REMOVE_SELECT] Done: removed")
        else:
            embed = discord.Embed(title="❌ Error", description=MSG_REJECTED_UNBAN_FAIL, color=discord.Color.red())
            print(f"[REJECTED_REMOVE_SELECT] Done: remove failed")

        music_thumb = f"https://img.youtube.com/vi/{youtube_id}/hqdefault.jpg"
        embed.set_thumbnail(url=music_thumb)
        await interaction.response.edit_message(content=None, embed=embed, view=None)
