from __future__ import annotations

import discord

from ..domain.state import MusicData, PlayerState


class PlayerPresenter:
    def build_player_embed(self, state: PlayerState):
        if not state.queue:
            return discord.Embed(title="No hay canciones en la playlist", color=discord.Color.red())

        song: MusicData | None = state.current_song
        if not song:
            return discord.Embed(title="No hay canción reproduciéndose", color=discord.Color.red())

        embed = discord.Embed(
            title=song.get("title", "Unknown"),
            description=f"👤 {song.get('uploader', 'Unknown')}",
            color=discord.Color.green(),
        )

        if song.get("source") == "ai":
            embed.add_field(name="💡 Recomendación IA", value="Esta canción fue sugerida por inteligencia artificial", inline=False)

        thumbnail = f"https://img.youtube.com/vi/{song.get('id')}/hqdefault.jpg"
        embed.set_thumbnail(url=thumbnail)
        embed.set_footer(text=f"Canción {state.current_index + 1} de {len(state.queue)}")
        return embed

    def build_end_embed(self) -> discord.Embed:
        return discord.Embed(
            title="🏁 No hay más canciones",
            description="La playlist ha terminado. ¿Qué quieres hacer?",
            color=discord.Color.yellow()
        )
