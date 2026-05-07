from __future__ import annotations

from discord.ui import View
from .selects import DeleteItemsSelect
from typing import TYPE_CHECKING 

if TYPE_CHECKING:
    from ..cog import Roulette
class DeleteRouletteItemView(View):
    def __init__(self,cog:Roulette, options:list[str]):
        super().__init__(timeout=30)
        self.add_item(DeleteItemsSelect(cog=cog,options=options))
