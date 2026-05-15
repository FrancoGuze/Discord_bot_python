from __future__ import annotations
from typing import TYPE_CHECKING

import discord
from discord import Interaction, SelectOption

if TYPE_CHECKING:
    from ..cog import Music


class FavouriteRemoveSelect(discord.ui.Select):
    def __init__(self, cog: "Music", options_list):
        self.raw_list = options_list
        self.cog = cog
        parsed_options = [
            SelectOption(label=song.get("title", "unknown"), value=str(i), description=song.get("uploader", "default"))
            for i, song in enumerate(options_list, start=0)
        ]
        super().__init__(placeholder="Elije la canción que quieres eliminar de favoritos", min_values=1, max_values=1, options=parsed_options)

    async def callback(self, interaction: Interaction):
        print(f"[FAVOURITE_REMOVE_SELECT] Init")
        index = int(self.values[0])
        if index < 0 or index >= len(self.raw_list):
            print(f"[FAVOURITE_REMOVE_SELECT] Done: invalid index")
            return

        song = self.raw_list[index]
        youtube_id = song.get("id", "")
        removed = self.cog.favourite_repo.remove_favourite(youtube_id)

        if removed:
            embed = discord.Embed(title="✅ Canción eliminada de favoritos", description=f"{song.get('title')} - {song.get('uploader')}", color=discord.Color.green())
            print(f"[FAVOURITE_REMOVE_SELECT] Done: removed")
        else:
            embed = discord.Embed(title="❌ Error al eliminar de favoritos", description=f"No se pudo eliminar {song.get('title')}", color=discord.Color.red())
            print(f"[FAVOURITE_REMOVE_SELECT] Done: remove failed")

        music_thumb = f"https://img.youtube.com/vi/{song.get('id')}/hqdefault.jpg"
        embed.set_thumbnail(url=music_thumb)
        await interaction.response.edit_message(content=None, embed=embed, view=None)