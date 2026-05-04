from __future__ import annotations

import discord
from discord import Interaction


class NextButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(label="⏭️", style=discord.ButtonStyle.green)

    async def callback(self, interaction: Interaction):
        valid, vc = await self.cog.validate_and_respond(interaction)
        if not valid:
            return
        await self.cog.player.play_next(vc)
        await interaction.response.defer()


class PrevButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(label="⏮️", style=discord.ButtonStyle.green)

    async def callback(self, interaction: Interaction):
        valid, vc = await self.cog.validate_and_respond(interaction)
        if not valid:
            return
        await self.cog.player.play_prev(vc)
        await interaction.response.defer()


class PauseResumeButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(label="⏯️", style=discord.ButtonStyle.secondary)

    async def callback(self, interaction: Interaction):
        valid, vc = await self.cog.validate_and_respond(interaction)
        if not valid:
            return

        self.cog.player.pause_resume_song(vc)
        await interaction.response.defer()
        from .views import PlayerView

        await interaction.message.edit(embed=self.cog.player.build_player_embed(), view=PlayerView(self.cog))


class LoopButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(label="🔁", style=discord.ButtonStyle.success if cog.state.loop else discord.ButtonStyle.gray)

    async def callback(self, interaction: Interaction):
        self.cog.state.loop = not self.cog.state.loop
        from .views import PlayerView

        await interaction.message.edit(embed=self.cog.player.build_player_embed(), view=PlayerView(self.cog))


class ShuffleButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(label="🔀", style=discord.ButtonStyle.success if cog.state.shuffle else discord.ButtonStyle.gray)

    async def callback(self, interaction: Interaction):
        self.cog.state.shuffle = not self.cog.state.shuffle
        self.cog.player.rebuild_queue(self.cog.state.shuffle)
        from .views import PlayerView

        await interaction.message.edit(embed=self.cog.player.build_player_embed(), view=PlayerView(self.cog))
