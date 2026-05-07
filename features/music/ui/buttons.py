from __future__ import annotations

import discord
from discord import Interaction


class NextButton(discord.ui.Button):
    def __init__(self, cog):
        self.cog = cog
        super().__init__(label="⏭️", style=discord.ButtonStyle.green)

    async def callback(self, interaction: Interaction):
        print(f"[NEXT_BUTTON] Init")
        await interaction.response.defer()

        valid, vc = await self.cog.validate_and_respond(interaction)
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

        valid, vc = await self.cog.validate_and_respond(interaction)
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
        valid, vc = await self.cog.validate_and_respond(interaction)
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
        super().__init__(label="🔁", style=discord.ButtonStyle.success if cog.state.loop else discord.ButtonStyle.gray)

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
        super().__init__(label="🔀", style=discord.ButtonStyle.success if cog.state.shuffle else discord.ButtonStyle.gray)

    async def callback(self, interaction: Interaction):
        print(f"[SHUFFLE_BUTTON] Init")
        self.cog.state.shuffle = not self.cog.state.shuffle
        self.cog.player.rebuild_queue(self.cog.state.shuffle)
        print(f"[SHUFFLE_BUTTON] Done: shuffle={self.cog.state.shuffle}")
        from .views import PlayerView
        # await interaction.response.defer()
        await interaction.response.edit_message(embed=self.cog.player.build_player_embed(), view=PlayerView(self.cog))
