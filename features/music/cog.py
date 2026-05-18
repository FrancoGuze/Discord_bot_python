from __future__ import annotations

import discord
from discord import Interaction, app_commands
from discord.ext import commands

from shared.discord.icons import AppIcons

from .core.player import MusicPlayerService
from .domain.state import PlayerState
from .infrastructure.repositories import PlaylistRepository
from .infrastructure.vibe_repository import VibeRepository
from .infrastructure.favourite_repository import FavouriteRepository
from .infrastructure.rejected_repository import RejectedRepository
from .services.lastfm_service import LastFmService
from .ui import commands as music_commands


class Music(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.state = PlayerState()
        self.lastfm_service = LastFmService()
        self.vibe_repo = VibeRepository()
        self.favourite_repo = FavouriteRepository()
        self.rejected_repo = RejectedRepository()
        self.player = MusicPlayerService(bot=bot, state=self.state, cog=self, lastfm_service=self.lastfm_service, vibe_repo=self.vibe_repo, rejected_repo=self.rejected_repo)
        self.repo = PlaylistRepository()
        self.icons = AppIcons(self.bot)
        # Estado de playlists en memoria
        playlists = self.repo.list_playlists()
        self.playlists_list: list[str] = [p["name"] for p in playlists]
        print(f"[Music __init__] playlists_list initialized: {self.playlists_list}")

    @commands.Cog.listener()
    async def on_ready(self):
        print("Music cog is up!")
        print(f"Music cog commmands: {len(self.__cog_app_commands__)}")
        await self.icons.load()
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

    @app_commands.command(name="set_vibe", description="Configura tu vibe musical para las recomendaciones")
    @app_commands.describe(vibe="Descripción de tu gusto musical (máximo 100 caracteres)")
    async def set_vibe(self, interaction: Interaction, vibe: str):
        from features.music.app.use_cases.set_vibe import SetVibeUseCase
        use_case = SetVibeUseCase()
        result = use_case.execute(self, interaction.user.id, vibe)
        await interaction.response.send_message(result.message, ephemeral=True)

    @app_commands.command(name="clear_vibe", description="Elimina tu vibe musical configurado")
    async def clear_vibe(self, interaction: Interaction):
        from features.music.app.use_cases.clear_vibe import ClearVibeUseCase
        use_case = ClearVibeUseCase()
        result = use_case.execute(self, interaction.user.id)
        await interaction.response.send_message(result.message, ephemeral=True)

    @app_commands.command(name="get_vibe", description="Muestra tu vibe musical actual")
    async def get_vibe(self, interaction: Interaction):
        from features.music.app.use_cases.get_vibe import GetVibeUseCase
        use_case = GetVibeUseCase()
        result = use_case.execute(self, interaction.user.id)
        await interaction.response.send_message(result.message, ephemeral=True)

    @app_commands.command(name="set_volume", description="Configura el volumen del reproductor (0-100)")
    @app_commands.describe(volume="Volumen de 0 a 100")
    async def set_volume_cmd(self, interaction: Interaction, volume: app_commands.Range[int, 0, 100]):
        await music_commands.set_volume(self, interaction, volume)

    @app_commands.command(name="cargar_favoritos", description="Carga las canciones favoritas en la queue")
    @app_commands.describe(replace="Reemplazar la queue actual (True) o agregar al final (False)")
    async def cargar_favoritos_cmd(self, interaction: Interaction, replace: bool = True):
        from .ui import commands as music_commands
        await music_commands.cargar_favoritos(self, interaction, replace)

    @app_commands.command(name="favoritos", description="Ver la lista de canciones favoritas")
    async def ver_favoritos_cmd(self, interaction: Interaction):
        from .ui import commands as music_commands
        await music_commands.ver_favoritos(self, interaction)

    @app_commands.command(name="sacar_favorito", description="Eliminar una canción de favoritos")
    async def sacar_favorito_cmd(self, interaction: Interaction):
        from .ui import commands as music_commands
        await music_commands.sacar_favorito(self, interaction)

    @app_commands.command(name="rejected_songs", description="Ver y gestionar canciones rechazadas por IA")
    async def rejected_songs_cmd(self, interaction: Interaction):
        from .ui import commands as music_commands
        await music_commands.rejected_songs(self, interaction)


async def setup(bot: commands.Bot):
    print("Music cog setup")
    await bot.add_cog(Music(bot))
