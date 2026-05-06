from __future__ import annotations

from collections.abc import Awaitable, Callable

import discord
from discord import Interaction


class GameSelect(discord.ui.Select):
    def __init__(self, options: list[discord.SelectOption], on_game_selected: Callable[[Interaction, str], Awaitable[None]]):
        super().__init__(
            placeholder="Elegí un juego",
            options=options,
            min_values=1,
            max_values=1,
        )
        self.on_game_selected = on_game_selected

    async def callback(self, interaction: Interaction):
        game_id = self.values[0]
        await self.on_game_selected(interaction, game_id)


class GameSelectView(discord.ui.View):
    def __init__(self, options: list[discord.SelectOption], on_game_selected: Callable[[Interaction, str], Awaitable[None]]):
        super().__init__()
        self.add_item(GameSelect(options=options, on_game_selected=on_game_selected))
