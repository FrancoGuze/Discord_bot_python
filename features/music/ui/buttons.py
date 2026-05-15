from __future__ import annotations

import asyncio
import discord
from discord import Interaction

from ..app.validators import validate_and_respond, validate_vc


class NextButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(emoji="⏭️", style=discord.ButtonStyle.green)

    async def callback(self, interaction: Interaction):
        print(f"[NEXT_BUTTON] Init")
        await interaction.response.defer()

        valid, vc = await validate_and_respond(interaction)
        if not valid:
            print(f"[NEXT_BUTTON] Done: not valid")
            return
        await self.cog.player.play_next(vc)
        print(f"[NEXT_BUTTON] Done: played next")


class PrevButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(emoji="⏮️", style=discord.ButtonStyle.green)

    async def callback(self, interaction: Interaction):
        print(f"[PREV_BUTTON] Init")
        await interaction.response.defer()

        valid, vc = await validate_and_respond(interaction)
        if not valid:
            print(f"[PREV_BUTTON] Done: not valid")
            return
        await self.cog.player.play_prev(vc)
        print(f"[PREV_BUTTON] Done: played prev")


class PauseResumeButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(emoji="⏯️", style=discord.ButtonStyle.secondary)

    async def callback(self, interaction: Interaction):
        print(f"[PAUSE_RESUME_BUTTON] Init")
        valid, vc = await validate_and_respond(interaction)
        if not valid:
            print(f"[PAUSE_RESUME_BUTTON] Done: not valid")
            return

        self.cog.player.pause_resume_song(vc)
        print(f"[PAUSE_RESUME_BUTTON] Done: toggled")
        # await interaction.response.defer()
        from .views import PlayerView

        await interaction.response.edit_message(embed=self.cog.player.build_player_embed(), view=PlayerView(self.cog))
class LoopButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(emoji="🔁", style=discord.ButtonStyle.success if cog.state.loop else discord.ButtonStyle.gray)

    async def callback(self, interaction: Interaction):
        print(f"[LOOP_BUTTON] Init")
        self.cog.state.loop = not self.cog.state.loop
        print(f"[LOOP_BUTTON] Done: loop={self.cog.state.loop}")
        from .views import PlayerView
        # await interaction.response.defer()
        await interaction.response.edit_message(embed=self.cog.player.build_player_embed(), view=PlayerView(self.cog))


class ShuffleButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(emoji="🔀", style=discord.ButtonStyle.success if cog.state.shuffle else discord.ButtonStyle.gray)

    async def callback(self, interaction: Interaction):
        print(f"[SHUFFLE_BUTTON] Init")
        self.cog.state.shuffle = not self.cog.state.shuffle
        self.cog.player.rebuild_queue(self.cog.state.shuffle)
        print(f"[SHUFFLE_BUTTON] Done: shuffle={self.cog.state.shuffle}")
        from .views import PlayerView
        # await interaction.response.defer()
        await interaction.response.edit_message(embed=self.cog.player.build_player_embed(), view=PlayerView(self.cog))


class VolumeUpButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        # Show volume percentage as label
        vol_pct = int(cog.state.volume * 100)
        super().__init__(emoji="🔊", label=f"{vol_pct}%", style=discord.ButtonStyle.secondary)

    async def callback(self, interaction: Interaction):
        print(f"[VOLUME_UP_BUTTON] Init")
        from ..app.use_cases.volume_control import VolumeControlUseCase
        from ..app.validators import validate_vc
        from .views import PlayerView

        valid, vc, error = validate_vc(interaction)
        if not valid:
            await interaction.response.send_message(error, ephemeral=True)
            return

        use_case = VolumeControlUseCase()
        result, message = use_case.execute(self.cog, vc, direction=+1)
        print(f"[VOLUME_UP_BUTTON] Done: {result}")

        # Update the player embed to reflect new volume
        await interaction.response.edit_message(
            embed=self.cog.player.build_player_embed(),
            view=PlayerView(self.cog),
        )


class VolumeDownButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        vol_pct = int(cog.state.volume * 100)
        super().__init__(emoji="🔉", label=f"{vol_pct}%", style=discord.ButtonStyle.secondary)

    async def callback(self, interaction: Interaction):
        print(f"[VOLUME_DOWN_BUTTON] Init")
        from ..app.use_cases.volume_control import VolumeControlUseCase
        from ..app.validators import validate_vc
        from .views import PlayerView

        valid, vc, error = validate_vc(interaction)
        if not valid:
            await interaction.response.send_message(error, ephemeral=True)
            return

        use_case = VolumeControlUseCase()
        result, message = use_case.execute(self.cog, vc, direction=-1)
        print(f"[VOLUME_DOWN_BUTTON] Done: {result}")

        # Update the player embed to reflect new volume
        await interaction.response.edit_message(
            embed=self.cog.player.build_player_embed(),
            view=PlayerView(self.cog),
        )


class RestartQueueButton(discord.ui.Button):
    def __init__(self, cog, vc, build_embed, build_view):
        self.cog = cog
        self.vc = vc
        self.build_embed = build_embed
        self.build_view = build_view
        super().__init__(label="Reiniciar", style=discord.ButtonStyle.primary)

    async def callback(self, interaction: Interaction):
        print(f"[RESTART_QUEUE_BUTTON] Init")
        await interaction.response.defer()
        
        # Reiniciar playlist: setear current_index a 0
        self.cog.state.current_index = 0
        self.cog.state.current_song = None
        print(f"[RESTART_QUEUE_BUTTON] Reset current_index to 0")
        
        # Reproducir desde el inicio
        await self.cog.player.play_current(self.vc, self.build_embed, self.build_view)
        print(f"[RESTART_QUEUE_BUTTON] Done: restarting playback")
        
        # Eliminar el mensaje de fin de playlist (puede ya no existir)
        try:
            await interaction.message.delete()
        except discord.NotFound:
            pass  # El mensaje fue eliminado o expiró, no es un error


class LoadRandomPlaylistButton(discord.ui.Button):
    def __init__(self, cog, vc, build_embed, build_view):
        self.cog = cog
        self.vc = vc
        self.build_embed = build_embed
        self.build_view = build_view
        super().__init__(label="Aleatoria", style=discord.ButtonStyle.secondary)

    async def callback(self, interaction: Interaction):
        print(f"[LOAD_RANDOM_PLAYLIST_BUTTON] Init")
        await interaction.response.defer()

        import random
        # Seleccionar playlist aleatoria de playlists_list
        playlist_name = random.choice(self.cog.playlists_list)
        print(f"[LOAD_RANDOM_PLAYLIST_BUTTON] Selected: {playlist_name}")

        # Cargar playlist desde repo
        songs = self.cog.repo.load_playlist(playlist_name)
        if not songs:
            print(f"[LOAD_RANDOM_PLAYLIST_BUTTON] Failed to load playlist")
            return

        # Reemplazar queue con replace=True
        self.cog.state.main_queue = songs
        self.cog.state.queue = songs.copy()
        self.cog.state.current_index = 0
        self.cog.state.current_song = None

        print(f"[LOAD_RANDOM_PLAYLIST_BUTTON] Loaded {len(songs)} songs, restarting playback")

        # Reproducir
        await self.cog.player.play_current(self.vc, self.build_embed, self.build_view)
        print(f"[LOAD_RANDOM_PLAYLIST_BUTTON] Done")

        # Eliminar el mensaje de fin de playlist (puede ya no existir)
        try:
            await interaction.message.delete()
        except discord.NotFound:
            pass  # El mensaje fue eliminado o expiró, no es un error


class AIRecommendationsButton(discord.ui.Button):
    """Botón para activar/desactivar recomendaciones de IA."""

    def __init__(self, cog):
        self.cog = cog
        # Estilo: verde si está activado, gris si está desactivado
        style = discord.ButtonStyle.success if cog.state.generate_ai_recommendations else discord.ButtonStyle.gray
        super().__init__(emoji="💡", label="IA", style=style)

    async def callback(self, interaction: Interaction):
        print(f"[AI_RECOMMENDATIONS_BUTTON] Init")

        # Toggle del flag
        self.cog.state.generate_ai_recommendations = not self.cog.state.generate_ai_recommendations

        print(f"[AI_RECOMMENDATIONS_BUTTON] Done: generate_ai_recommendations={self.cog.state.generate_ai_recommendations}")

        # Si se activa, delegar al servicio (él valida internamente)
        if self.cog.state.generate_ai_recommendations:
            asyncio.create_task(self.cog.player.recommendation_service.ensure_recommendations())

        # Actualizar la view (mismo patrón que Loop y Shuffle)
        from .views import PlayerView
        await interaction.response.edit_message(embed=self.cog.player.build_player_embed(), view=PlayerView(self.cog))


class FavouriteButton(discord.ui.Button):
    """Toggle favourite for the current song."""

    def __init__(self, cog):
        self.cog = cog
        current_song = cog.state.current_song
        is_fav = False
        if current_song and current_song.get("id"):
            is_fav = cog.favourite_repo.is_favourited(current_song.get("id", ""))
        emoji = "❤️" if is_fav else "🤍"
        super().__init__(emoji=emoji, style=discord.ButtonStyle.secondary)

    async def callback(self, interaction: Interaction):
        print(f"[FAVOURITE_BUTTON] Init")
        from ..app.use_cases.toggle_favourite import ToggleFavouriteUseCase
        from .views import PlayerView

        use_case = ToggleFavouriteUseCase()
        result, message = use_case.execute(self.cog)

        # Re-render the view with updated favourite state
        await interaction.response.edit_message(
            embed=self.cog.player.build_player_embed(),
            view=PlayerView(self.cog),
        )

        # Send feedback ephemeral
        try:
            await interaction.followup.send(message, ephemeral=True)
        except Exception:
            pass


class DisconnectButton(discord.ui.Button):
    """Disconnect the bot from the voice channel without resetting the queue."""

    def __init__(self, cog):
        self.cog = cog
        super().__init__(emoji="🔌", style=discord.ButtonStyle.danger)

    async def callback(self, interaction: Interaction):
        print(f"[DISCONNECT_BUTTON] Init")
        from ..app.validators import validate_vc
        from ...messages import MSG_BOT_DISCONNECTED, MSG_BOT_REMOVED

        valid, vc, error = validate_vc(interaction)
        if not valid:
            await interaction.response.send_message(error, ephemeral=True)
            return

        await vc.disconnect()
        print(f"[DISCONNECT_BUTTON] Done: disconnected")
        await interaction.response.send_message(MSG_BOT_DISCONNECTED, ephemeral=True)
