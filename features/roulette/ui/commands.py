from __future__ import annotations

from typing import TYPE_CHECKING
import discord
from discord import Interaction
from features.roulette.ui.view import DeleteRouletteItemView
from shared.discord.responders import send_interaction_message
from ..constants import (
    EMBED_LIST_DESCRIPTION,
    EMBED_LIST_TITLE,
    EMBED_SPIN_DESCRIPTION,
    EMBED_SPIN_FOOTER_KEEP,
    EMBED_SPIN_FOOTER_RESET,
    EMBED_SPIN_TITLE,
    MSG_ADD_MANY_HEADER,
    MSG_ADD_ONE,
    MSG_INVALID_INPUT,
    MSG_LIST_EMPTY,
    MSG_SELECT_REMOVE,
    MSG_UNEXPECTED_ERROR,
)
if TYPE_CHECKING:
    from ..cog import Roulette

async def add_roulette_list(cog:"Roulette",interaction:Interaction,items:str):
    try:
        if not items.strip():
            await send_interaction_message(interaction=interaction, content=MSG_INVALID_INPUT, ephemeral=True)
            return

        split_items = items.split(",")
        final_items = [item.strip() for item in split_items if item.strip()]

        if not final_items:
            await send_interaction_message(interaction=interaction, content=MSG_INVALID_INPUT, ephemeral=True)
            return

        cog.state.roulette_items.extend(final_items)

        if len(final_items) == 1:
            res_msg = MSG_ADD_ONE.format(item=final_items[0])
        else:
            list_msg = "\n".join(f"{i}. {item}" for i, item in enumerate(final_items, start=1))
            res_msg = f"{MSG_ADD_MANY_HEADER}\n{list_msg}"

        await send_interaction_message(interaction=interaction, content=res_msg, ephemeral=True)
    except Exception as e:
        print(f"[ROULETTE/ADD_LIST/ERROR] {e}")
        await send_interaction_message(interaction=interaction, content=MSG_UNEXPECTED_ERROR, ephemeral=True)

async def remove_from_roulette_list(cog:"Roulette",interaction:Interaction):
    try:
        await interaction.response.defer()

        if not cog.state.roulette_items:
            await send_interaction_message(interaction=interaction, content=MSG_LIST_EMPTY, ephemeral=True)
            return

        view = DeleteRouletteItemView(cog, cog.state.roulette_items)
        await interaction.followup.send(view=view, content=MSG_SELECT_REMOVE, ephemeral=True)
    except Exception as e:
        print(f"[ROULETTE/REMOVE_LIST/ERROR] {e}")
        await send_interaction_message(interaction=interaction, content=MSG_UNEXPECTED_ERROR, ephemeral=True)


async def spin_roulette(cog: "Roulette", interaction: Interaction, keep_list: bool):
    try:
        winner = cog.spin_service.spin(keep_list=keep_list)
        if not winner:
            await send_interaction_message(interaction=interaction, content=MSG_LIST_EMPTY, ephemeral=True)
            return

        embed = discord.Embed(
            title=EMBED_SPIN_TITLE,
            description=EMBED_SPIN_DESCRIPTION.format(winner=winner),
            color=discord.Color.gold(),
        )
        footer_msg = EMBED_SPIN_FOOTER_KEEP if keep_list else EMBED_SPIN_FOOTER_RESET
        embed.set_footer(text=footer_msg)

        await interaction.response.send_message(embed=embed)
    except Exception as e:
        print(f"[ROULETTE/SPIN/ERROR] {e}")
        await send_interaction_message(interaction=interaction, content=MSG_UNEXPECTED_ERROR, ephemeral=True)


async def see_roulette_list(cog: "Roulette", interaction: Interaction):
    try:
        if not cog.state.roulette_items:
            await send_interaction_message(interaction=interaction, content=MSG_LIST_EMPTY, ephemeral=True)
            return

        items = "\n".join(
            f"{i}. {item}"
            for i, item in enumerate(cog.state.roulette_items, start=1)
        )

        embed = discord.Embed(
            title=EMBED_LIST_TITLE,
            description=EMBED_LIST_DESCRIPTION.format(items=items),
            color=discord.Color.blurple(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)
    except Exception as e:
        print(f"[ROULETTE/SEE_LIST/ERROR] {e}")
        await send_interaction_message(interaction=interaction, content=MSG_UNEXPECTED_ERROR, ephemeral=True)
