from discord.ext.commands import Bot

from .icons_config import (
    ICON_RECOMMENDATIONS,
    ICON_VOLUME_DOWN,
    ICON_VOLUME_UP,
    ICON_STOP_PLAYER,
    ICON_SHUFFLE,
    ICON_REPEAT,
    ICON_PLAY,
    ICON_PAUSE,
    ICON_FAVOURITE,
    ICON_NO_FAVOURITE,
    ICON_SKIP_SONG,
    ICON_PREV_SONG,
)


class AppIcons:
    def __init__(self, bot: Bot):
        self.bot = bot
        self.emojis: list = []

    async def load(self):
        self.emojis = await self.bot.fetch_application_emojis()

    def _search_icon(self,wanted_emoji:str):
        if not self.emojis:
            return None
        return next((emoji for emoji in self.emojis if emoji.name == wanted_emoji),None)
    # ── Button icons with Unicode fallbacks ────────────────────────

    def skip_song(self):
        """⏭️ skip song icon."""
        return self._search_icon(ICON_SKIP_SONG) or "⏭️"

    def prev_song(self):
        """⏮️ prev song icon."""
        return self._search_icon(ICON_PREV_SONG) or "⏮️"

    def pause(self):
        """⏸️ pause icon."""
        return self._search_icon(ICON_PAUSE) or "⏸️"

    def play(self):
        """▶️ play icon."""
        return self._search_icon(ICON_PLAY) or "▶️"

    def loop(self):
        """🔁 loop icon."""
        return self._search_icon(ICON_REPEAT) or "🔁"

    def shuffle(self):
        """🔀 shuffle icon."""
        return self._search_icon(ICON_SHUFFLE) or "🔀"

    def volume_up(self):
        """🔊 volume up icon."""
        return self._search_icon(ICON_VOLUME_UP) or "🔊"

    def volume_down(self):
        """🔉 volume down icon."""
        return self._search_icon(ICON_VOLUME_DOWN) or "🔉"

    def recommendations(self):
        """💡 AI recommendations icon."""
        return self._search_icon(ICON_RECOMMENDATIONS) or "💡"

    def favourite(self):
        """❤️ favourited icon."""
        return self._search_icon(ICON_FAVOURITE) or "❤️"

    def no_favourite(self):
        """🤍 not favourited icon."""
        return self._search_icon(ICON_NO_FAVOURITE) or "🤍"

    def stop_player(self):
        """🔌 disconnect / stop icon."""
        return self._search_icon(ICON_STOP_PLAYER) or "🔌"