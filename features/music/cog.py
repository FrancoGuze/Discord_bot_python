from __future__ import annotations

import discord
from discord import Interaction, app_commands
from discord.ext import commands

from shared.discord.responders import send_interaction_message
from .app.validators import is_bot_in_vc, is_user_in_vc, validate_interaction
from .core.player import MusicPlayerService
from .types import PlayerState
from .ui import commands as music_commands


class Music(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.state = PlayerState()
        self.player = MusicPlayerService(bot=bot, state=self.state)

    @commands.Cog.listener()
    async def on_ready(self):
        print("Music cog is up!")
        print(f"Music cog commmands: {len(self.__cog_app_commands__)}")

    def is_user_in_vc(self, interaction: Interaction):
        return is_user_in_vc(interaction)

    def is_bot_in_vc(self, interaction: Interaction):
        return is_bot_in_vc(interaction)

    def validate_interaction(self, interaction: Interaction):
        return validate_interaction(interaction)

    async def validate_and_respond(self, interaction: Interaction):
        valid, result = self.validate_interaction(interaction)
        if not valid:
            await send_interaction_message(interaction, result, ephemeral=True)
            return False, None
        return True, result

    async def add_move_bot(self, channel: discord.abc.Connectable, vc: discord.VoiceClient | None = None):
        if not vc:
            return await channel.connect()
        if vc.channel.id == channel.id:
            return vc
        await vc.move_to(channel)
        return vc

    async def remove_bot(self, interaction: Interaction, vc: discord.VoiceClient | None = None):
        if not vc:
            vc = interaction.guild.voice_client
            if not vc:
                return
        await vc.disconnect()

    @app_commands.command(name="playlist", description="Ver la playlist actual")
    async def see_playlist(self, interaction: Interaction):
        await music_commands.see_playlist(self, interaction)

    @app_commands.command(name="song_add", description="Ingresa un nombre y selecciona la opcion que prefieras")
    async def search_and_add(self, interaction: Interaction, music: str):
        await music_commands.search_and_add(self, interaction, music)

    @app_commands.command(name="song_remove", description="Elimina una cancion de la playlist")
    async def remove_song(self, interaction: Interaction):
        await music_commands.remove_song(self, interaction)

    @app_commands.command(name="music_bot_remove", description="Quita al bot del chat de voz")
    async def remove_bot_from_vc(self, interaction: Interaction):
        await music_commands.remove_bot_from_vc(self, interaction)

    @app_commands.command(name="music_bot_start", description="Agrega el bot de musica al servidor y comienza a escuchar musica")
    async def start_music(self, interaction: Interaction):
        await music_commands.start_music(self, interaction)

    @app_commands.command(name="song_skip")
    async def skip_song(self, interaction: Interaction):
        await music_commands.skip_song(self, interaction)

    @app_commands.command(name="song_prev")
    async def prev_song(self, interaction: Interaction):
        await music_commands.prev_song(self, interaction)

    @app_commands.command(name="loop_queue", description="Funcion para alternar entre el modo bucle y estandar")
    @app_commands.describe(set_loop_state="Activar o desactivar el modo bucle")
    async def alternate_loop(self, interaction: Interaction, set_loop_state: bool):
        await music_commands.alternate_loop(self, interaction, set_loop_state)

    @app_commands.command(name="shuffle_queue", description="Funcion para alternar entre modo aleatorio y estandar")
    @app_commands.describe(set_shuffle_state="Activar o desactivar el modo aleatorio")
    async def alternate_shuffle(self, interaction: Interaction, set_shuffle_state: bool):
        await music_commands.alternate_shuffle(self, interaction, set_shuffle_state)

    @app_commands.command(name="song_pause_resume")
    async def alternate_song(self, interaction: Interaction):
        await music_commands.alternate_song(self, interaction)


async def setup(bot: commands.Bot):
    print("Music cog setup")
    await bot.add_cog(Music(bot))
