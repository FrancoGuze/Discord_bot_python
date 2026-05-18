from __future__ import annotations

from typing import TYPE_CHECKING

import discord
from discord import Interaction, SelectOption

from ..domain.state import MusicData
from ..app.validators import validate_interaction
from ..messages import MSG_REMOVE_RESULT, MSG_REMOVE_RESULT_DETAILS, MSG_REMOVE_RESULT_SINGLE, MSG_REMOVE_FAILED

if TYPE_CHECKING:
    from ..cog import Music

# Discord max select options and max selectable values
MAX_SELECT_OPTIONS = 25


class OptionsList(discord.ui.Select):
    def __init__(self, cog: "Music", options_list, add: bool):
        self.raw_list = options_list
        self.cog = cog
        self.add = add
        parsed_options_list = [
            SelectOption(label=song.get("title", "unknown")[:100], value=str(i), description=song.get("uploader", "default")[:100])
            for i, song in enumerate(options_list, start=0)
        ]

        # In remove mode, allow multi-select (up to Discord max 25)
        max_values = 1 if add else min(len(parsed_options_list), MAX_SELECT_OPTIONS)
        super().__init__(
            placeholder="Elige una canción para agregar" if add else "Elige las canciones a eliminar",
            min_values=1,
            max_values=max_values,
            options=parsed_options_list,
        )

    async def callback(self, interaction: Interaction):
        print(f"[OPTIONS_LIST] Init: add={self.add}, selected={len(self.values)}")

        if self.add:
            await self._handle_add(interaction)
        else:
            await self._handle_remove(interaction)

    async def _handle_add(self, interaction: Interaction):
        """Handle single-song add (unchanged behavior)."""
        index = int(self.values[0])
        if index < 0 or index >= len(self.raw_list):
            print(f"[OPTIONS_LIST] Done: invalid index")
            return

        music_data: MusicData = self.raw_list[index]
        success = await self.cog.player.add_to_playlist(music_data)
        if not success:
            print(f"[OPTIONS_LIST] Done: add failed")
            embed = discord.Embed(title="Error al agregar la canción", color=discord.Color.red())
            embed.set_footer(text="❌ Hubo un problema")
            await interaction.response.edit_message(content=None, embed=embed, view=None)
        else:
            from .views import PlayerView
            music_thumb = f"https://img.youtube.com/vi/{music_data.get('id')}/hqdefault.jpg"
            embed = discord.Embed(title=music_data.get("title", "Unknown"), color=discord.Color.green())
            embed.set_thumbnail(url=music_thumb)
            embed.add_field(name=f"Autor: {music_data.get('uploader')}", value="")
            embed.add_field(name="Reproducciones", value=f"{int(music_data.get('view_count', 0)):,}")
            embed.set_footer(text="✅ Agregada correctamente")
            await interaction.response.edit_message(content=None, embed=embed, view=None)
            valid, vc = validate_interaction(interaction=interaction)
            if valid and not vc.is_playing() and not vc.is_paused():
                print(f"[OPTIONS_LIST] Done: playing newly added song")
                await self.cog.player.play_current(
                    vc=vc,
                    build_embed=self.cog.player.build_player_embed,
                    build_view=lambda: PlayerView(self.cog),
                )
            else:
                print(f"[OPTIONS_LIST] Done: added to playlist")

    async def _handle_remove(self, interaction: Interaction):
        """Handle multi-song removal."""
        indexes = [int(v) for v in self.values]
        # Filter valid indexes
        indexes = [i for i in indexes if 0 <= i < len(self.raw_list)]
        if not indexes:
            print(f"[OPTIONS_LIST] Done: no valid indexes")
            return

        songs_to_remove: list[MusicData] = [self.raw_list[i] for i in indexes]
        song_ids = [song["internal_id"] for song in songs_to_remove]

        vc = interaction.guild.voice_client
        removed = await self.cog.player.remove_multiple_from_playlist(song_ids, vc)

        # Build feedback embed
        if not removed:
            embed = discord.Embed(
                title="❌ Error al eliminar",
                description=MSG_REMOVE_FAILED,
                color=discord.Color.red(),
            )
            print(f"[OPTIONS_LIST] Done: remove failed (none removed)")
        elif len(removed) == 1:
            # Single remove — show the song with thumbnail
            song = removed[0]
            description = f"**{song.get('title', 'Unknown')}** — {song.get('uploader', '')}"
            embed = discord.Embed(
                title="✅ Canción eliminada",
                description=description,
                color=discord.Color.green(),
            )
            music_thumb = f"https://img.youtube.com/vi/{song.get('id')}/hqdefault.jpg"
            embed.set_thumbnail(url=music_thumb)
            print(f"[OPTIONS_LIST] Done: 1 song removed")
        else:
            # Multi remove — list all removed songs
            song_lines = [f"• **{song.get('title', 'Unknown')}** — {song.get('uploader', '')}" for song in removed]
            songs_text = "\n".join(song_lines)
            description = MSG_REMOVE_RESULT_DETAILS.format(count=len(removed), songs=songs_text)
            embed = discord.Embed(
                title="✅ Canciones eliminadas",
                description=description,
                color=discord.Color.green(),
            )
            print(f"[OPTIONS_LIST] Done: {len(removed)} songs removed")

        await interaction.response.edit_message(content=None, embed=embed, view=None)