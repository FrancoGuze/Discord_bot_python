from __future__ import annotations

import discord

from .views import EndQueueView


class PlaybackViewFactory:
    def build_end_queue_view(self, cog, vc, build_embed, build_view) -> discord.ui.View:
        return EndQueueView(cog, vc, build_embed, build_view)
