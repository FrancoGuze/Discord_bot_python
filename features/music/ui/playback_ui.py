from __future__ import annotations

from .views import PlayerView


class PlaybackUIFactory:
    def __init__(self, cog):
        self.cog = cog

    def build_player_view(self):
        return PlayerView(self.cog)
