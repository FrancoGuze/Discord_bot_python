from __future__ import annotations

import discord
from discord import Interaction, app_commands
from discord.ext import commands

from shared.discord.responders import send_interaction_message
from .app.validators import is_bot_in_vc, is_user_in_vc, validate_interaction
from .core.player import MusicPlayerService
from .infrastructure.repositories import PlaylistRepository
from .types import PlayerState
from .ui import commands as music_commands


class Music(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.state = PlayerState()
        self.player = MusicPlayerService(bot=bot, state=self.state, cog=self)
        self.repo = PlaylistRepository()
        
        # Estado de playlists en memoria
        playlists = self.repo.list_playlists()
        self.playlists_list: list[str] = [p["name"] for p in playlists]
        print(f"[Music __init__] playlists_list initialized: {self.playlists_list}")

    @commands.Cog.listener()
    async def on_ready(self):
        print("Music cog is up!")
        print(f"Music cog commmands: {len(self.__cog_app_commands__)}")

    def is_user_in_vc(self, interaction: Interaction):
        print(f"[IS_USER_IN_VC] Init")
        result = is_user_in_vc(interaction)
        print(f"[IS_USER_IN_VC] Done: user_in_vc={result.get('user_in_vc')}")
        return result

    def is_bot_in_vc(self, interaction: Interaction):
        print(f"[IS_BOT_IN_VC] Init")
        result = is_bot_in_vc(interaction)
        print(f"[IS_BOT_IN_VC] Done: bot_in_vc={result.get('bot_in_vc')}")
        return result

    def validate_interaction(self, interaction: Interaction):
        print(f"[VALIDATE_INTERACTION] Init")
        result = validate_interaction(interaction)
        print(f"[VALIDATE_INTERACTION] Done: valid={result[0]}")
        return result

    async def validate_and_respond(self, interaction: Interaction):
        print(f"[VALIDATE_AND_RESPOND] Init")
        valid, result = self.validate_interaction(interaction)
        if not valid:
            await send_interaction_message(interaction, result, ephemeral=True)
            print(f"[VALIDATE_AND_RESPOND] Done: invalid, sent message")
            return False, None
        print(f"[VALIDATE_AND_RESPOND] Done: valid")
        return True, result

    async def add_move_bot(self, channel: discord.abc.Connectable, vc: discord.VoiceClient | None = None):
        print(f"[ADD_MOVE_BOT] Init")
        if not vc:
            print(f"[ADD_MOVE_BOT] Done: no vc, connecting")
            return await channel.connect()
        if vc.channel.id == channel.id:
            print(f"[ADD_MOVE_BOT] Done: already in correct channel")
            return vc
        await vc.move_to(channel)
        print(f"[ADD_MOVE_BOT] Done: moved to channel")
        return vc

    async def remove_bot(self, interaction: Interaction, vc: discord.VoiceClient | None = None):
        print(f"[REMOVE_BOT] Init")
        if not vc:
            vc = interaction.guild.voice_client
            if not vc:
                print(f"[REMOVE_BOT] Done: no vc found")
                return
        await vc.disconnect()
        print(f"[REMOVE_BOT] Done: disconnected")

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

    @app_commands.command(name="playlist_save", description="Guarda la playlist actual con un nombre")
    @app_commands.describe(name="Nombre de la playlist")
    async def save_playlist(self, interaction: Interaction, name: str):
        await music_commands.playlist_save(self, interaction, name)

    @app_commands.command(name="playlist_load", description="Carga una playlist guardada")
    @app_commands.describe(name="Nombre de la playlist")
    @app_commands.describe(replace="Reemplazar la queue actual en lugar de agregar")
    @app_commands.autocomplete(name=music_commands.playlist_autocomplete)
    async def load_playlist(self, interaction: Interaction, name: str, replace: bool = True):
        await music_commands.playlist_load(self, interaction, name, replace)

    @app_commands.command(name="playlist_delete", description="Elimina una playlist guardada")
    @app_commands.describe(name="Nombre de la playlist")
    async def delete_playlist(self, interaction: Interaction, name: str):
        await music_commands.playlist_delete(self, interaction, name)

    @app_commands.command(name="playlist_list", description="Lista todas las playlists guardadas")
    async def list_playlists(self, interaction: Interaction):
        await music_commands.playlist_list(self, interaction)

    @app_commands.command(name="db_init", description="Inicializa la base de datos")
    async def init_db(self, interaction: Interaction):
        await music_commands.db_init(self, interaction)


async def setup(bot: commands.Bot):
    print("Music cog setup")
    await bot.add_cog(Music(bot))
