from __future__ import annotations
from typing import TYPE_CHECKING
from attr.validators import instance_of
import discord
from discord import Interaction, SelectOption


from ..domain.state import MusicData
from ..app.validators import validate_interaction

if TYPE_CHECKING:
    from ..cog import Music

class OptionsList(discord.ui.Select):
    def __init__(self, cog: "Music", options_list, add: bool):
        self.raw_list = options_list
        self.cog = cog
        self.add = add
        parsed_options_list = [
            SelectOption(label=song.get("title", "unknown"), value=str(i), description=song.get("uploader", "default"))
            for i, song in enumerate(options_list, start=0)
        ]
        super().__init__(placeholder="Elije una de las canciones diponibles", min_values=1, max_values=1, options=parsed_options_list)

    async def callback(self, interaction: Interaction):
        print(f"[OPTIONS_LIST] Init")
        index = int(self.values[0])
        if index < 0 or index >= len(self.raw_list):
            print(f"[OPTIONS_LIST] Done: invalid index")
            return

        if self.add:
            music_data = self.raw_list[index]
            success = await self.cog.player.add_to_playlist(music_data)
            if not success:
                print(f"[OPTIONS_LIST] Done: add failed")
                embed = discord.Embed(title="Error al agregar la cancion", color=discord.Color.red())
                embed.set_footer(text="❌ Hubo un problema")
                await interaction.response.edit_message(content=None, embed=embed, view=None)
            else:
                from .views import PlayerView
                music_thumb = f"https://img.youtube.com/vi/{music_data.get('id')}/hqdefault.jpg"
                embed = discord.Embed(title=music_data.get("title", "Unknown"), color=discord.Color.green())
                embed.set_thumbnail(url=music_thumb)
                embed.add_field(name=f"Autor: {music_data.get('uploader')}", value="")
                embed.add_field(name="Reproducciones", value=f"{int(music_data.get("view_count")):,}")
                embed.set_footer(text="✅ Agregada correctamente")
                await interaction.response.edit_message(content=None, embed=embed, view=None)
                valid, vc = validate_interaction(interaction=interaction)
                if valid and not vc.is_playing() and not vc.is_paused():
                    print(f"[OPTIONS_LIST] Done: playing newly added song")
                    await self.cog.player.play_current(vc=vc,build_embed=self.cog.player.build_player_embed, build_view=lambda : PlayerView(self.cog))
                else:
                    print(f"[OPTIONS_LIST] Done: added to playlist")
        else:
            music_data: MusicData = self.raw_list[index]
            vc = interaction.guild.voice_client
            success = await self.cog.player.remove_from_playlist(song_id=music_data["internal_id"], vc=vc)
            music_thumb = f"https://img.youtube.com/vi/{music_data.get('id')}/hqdefault.jpg"

            if not success:
                error_msg = f"La canción {music_data.get('title')} no se pudo eliminar"
                embed = discord.Embed(title="❌ Error al eliminar esa cancion", description=error_msg, color=discord.Color.red())
                print(f"[OPTIONS_LIST] Done: remove failed")
            else:
                success_msg = f"La canción {music_data.get('title')} fue eliminada correctamente"
                embed = discord.Embed(title="✅ Cancion eliminada correctamente", description=success_msg, color=discord.Color.green())
                print(f"[OPTIONS_LIST] Done: removed")

            embed.set_thumbnail(url=music_thumb)
            await interaction.response.edit_message(content=None, embed=embed, view=None)
