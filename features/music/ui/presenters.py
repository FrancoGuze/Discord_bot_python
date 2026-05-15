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

        # Show duration if available
        duration = song.get("duration")
        if duration is not None:
            dur_str = self._format_time(duration)
            embed.add_field(name="⏱️ Duración", value=dur_str, inline=False)

        thumbnail = f"https://img.youtube.com/vi/{song.get('id')}/hqdefault.jpg"
        embed.set_thumbnail(url=thumbnail)

        # Volume in footer
        vol_pct = int(state.volume * 100)
        footer_parts = [f"🔊 {vol_pct}%", f"Canción {state.current_index + 1} de {len(state.queue)}"]
        embed.set_footer(text=" | ".join(footer_parts))
        return embed

    def build_end_embed(self) -> discord.Embed:
        return discord.Embed(
            title="🏁 No hay más canciones",
            description="La playlist ha terminado. ¿Qué quieres hacer?",
            color=discord.Color.yellow()
        )

    @staticmethod
    def _format_time(seconds: float) -> str:
        """Format seconds as MM:SS."""
        m, s = divmod(int(seconds), 60)
        return f"{m}:{s:02d}"
