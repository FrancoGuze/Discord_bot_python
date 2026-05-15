from __future__ import annotations

from discord.ui import View

from .buttons import LoopButton, NextButton, PauseResumeButton, PrevButton, ShuffleButton, RestartQueueButton, LoadRandomPlaylistButton, AIRecommendationsButton, VolumeUpButton, VolumeDownButton, SeekForwardButton, SeekBackwardButton
from .selects import OptionsList


class OptionsMusicView(View):
    def __init__(self, cog, options_list, add: bool):
        super().__init__(timeout=45)
        self.add_item(OptionsList(cog=cog, options_list=options_list, add=add))


class PlayerView(View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        # Row 1: Transport controls
        self.add_item(SeekBackwardButton(cog))
        self.add_item(PrevButton(cog))
        self.add_item(PauseResumeButton(cog))
        self.add_item(NextButton(cog))
        self.add_item(SeekForwardButton(cog))
        # Row 2: Volume + mode controls
        self.add_item(VolumeDownButton(cog))
        self.add_item(VolumeUpButton(cog))
        self.add_item(LoopButton(cog))
        self.add_item(ShuffleButton(cog))
        self.add_item(AIRecommendationsButton(cog))


class EndQueueView(View):
    """View mostrada cuando la cola de reproducción termina."""
    def __init__(self, cog, vc, build_embed, build_view):
        super().__init__(timeout=120)  # 2 minutos de timeout
        self.add_item(RestartQueueButton(cog, vc, build_embed, build_view))
        
        # Solo agregar botón de aleatoria si hay playlists disponibles
        if cog.playlists_list:
            self.add_item(LoadRandomPlaylistButton(cog, vc, build_embed, build_view))
