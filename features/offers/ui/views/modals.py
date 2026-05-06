from __future__ import annotations

from collections.abc import Awaitable, Callable

from discord import Interaction, TextStyle
from discord.ui import Modal, TextInput

from ...types import Mode
from shared.discord.responders import send_interaction_message


class SelectIndexModal(Modal):
    def __init__(
        self,
        results: list[dict],
        current_mode: Mode,
        on_deal_selected: Callable[[Interaction, str], Awaitable[None]],
    ):
        self.results = results
        self.current_mode = current_mode
        self.on_deal_selected = on_deal_selected
        super().__init__(title="Seleccionar juego")

    index_input = TextInput(
        label="Número de juego",
        placeholder="Escribí el número (1-5)",
        style=TextStyle.short,
    )

    async def on_submit(self, interaction: Interaction):
        try:
            idx = int(self.index_input.value) - 1
            if not (0 <= idx < len(self.results)):
                await send_interaction_message(interaction, "❌ Índice inválido. Elegí un número de la lista.")
                return

            item = self.results[idx]
            deal_id = item.get("dealID") if self.current_mode == "offers" else item.get("cheapestDealID")

            if not deal_id:
                await send_interaction_message(interaction, "❌ No se pudo obtener el deal seleccionado.")
                return

            await self.on_deal_selected(interaction, deal_id)
        except ValueError:
            await send_interaction_message(interaction, "❌ Escribí un número válido.")
