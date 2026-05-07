from __future__ import annotations

from discord import Interaction, SelectOption
from discord.ui import Select
from typing import TYPE_CHECKING 
from ..constants import MSG_REMOVE_RESULT, MSG_REMOVE_RESULT_EMPTY

if TYPE_CHECKING:
    from ..cog import Roulette

class DeleteItemsSelect(Select):
    def __init__(self, cog: Roulette, options:list[str]):
        self.cog = cog
        self.items = options

        parsed_options_list = [
            SelectOption(label=f"{i + 1}. {item}", value=str(i)) for i,item in enumerate(self.items,start=0)
        ]
        super().__init__(placeholder="Elige una opcion para eliminar",min_values=1, max_values=len(parsed_options_list), options=parsed_options_list)
    
    async def callback(self, interaction: Interaction):
        indexes = [int(index) for index in self.values]
        print(f"[ROULETTE/REMOVE_SELECT] Indexes to remove: {indexes}")
        prev_length = len(self.cog.state.roulette_items)
        self.cog.state.roulette_items = [item for i,item in enumerate(self.cog.state.roulette_items,start=0) if i not in indexes]
        actual_length = len(self.cog.state.roulette_items)

        removed_count = prev_length - actual_length

        if self.cog.state.roulette_items:
            items_msg = "\n".join(
                f"{i}. {item}"
                for i, item in enumerate(self.cog.state.roulette_items, start=1)
            )
            content = MSG_REMOVE_RESULT.format(count=removed_count, items=items_msg)
        else:
            content = MSG_REMOVE_RESULT_EMPTY.format(count=removed_count)

        for item in self.view.children:
            item.disabled = True

        await interaction.response.edit_message(content=content, view=self.view)
