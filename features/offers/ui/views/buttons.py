from __future__ import annotations

from collections.abc import Callable

from discord import Interaction
from discord.ui import Button, View, button

from .modals import SelectIndexModal


class SelectIndexButtonView(View):
    def __init__(self, modal_factory: Callable[[], SelectIndexModal]):
        super().__init__()
        self.modal_factory = modal_factory

    @button(label="Ver detalles")
    async def open_modal(self, interaction: Interaction, _: Button):
        await interaction.response.send_modal(self.modal_factory())
