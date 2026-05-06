from discord import Interaction
import discord
from ..infrastructure.cheapshark_client import fetch_deal_details
from typing import TYPE_CHECKING
from ..core.use_cases import get_game_details_use_case, search_games_use_case
from .presenters import format_deal_details_result, format_game_deals_result
from .views.selects import GameSelectView
from shared.discord.responders import send_interaction_message

if TYPE_CHECKING:
    from ..cog import Offers

from ..constants import ERROR_FETCH_FAILED


# async def use_fetch_offers_games(cog: "Offers", interaction: Interaction, title: str, mode: Mode = "offers", limit: int = 5):
#     # Validar mode: si es inválido, usar default 'offers'
#     valid_modes: set[Mode] = {"offers", "games"}
#     if mode not in valid_modes:
#         mode = "offers"  # Default seguro
    
#     url = GAMES_URL if mode == "games" else OFFERS_URL
#     print(url)
    
#     result = await fetch_offers_games(title=title, url=url, limit=limit)
#     if result is None:
#         print("Error fetching or invalid params")
#         await send_interaction_message(interaction, ERROR_FETCH_FAILED)
#         return None
    
#     # Si hay resultados, mostrarlos ordenados
#     if result:
#         if mode == "offers":
#             formatted = format_offers_results(result)
#         else:
#             formatted = format_games_results(result)
#         await send_interaction_message(interaction, formatted)
        
#         async def on_deal_selected(i: Interaction, selected_deal_id: str):
#             await use_fetch_deal_details(cog, i, selected_deal_id)

#         view = SelectIndexButtonView(
#             modal_factory=lambda: SelectIndexModal(
#                 results=result,
#                 current_mode=mode,
#                 on_deal_selected=on_deal_selected,
#             )
#         )
#         await interaction.followup.send("Escribí el número del juego que querés ver:", view=view)
    
#     return result


async def use_fetch_deal_details(cog: "Offers", interaction: Interaction, deal_id: str):
    print(f"deal_id: {deal_id}")
    result = await fetch_deal_details(deal_id)
    if result is None:
        await send_interaction_message(interaction, ERROR_FETCH_FAILED)
        return None
    
    print(f"Result: {result}")
    
    stores_map = cog.state.stores if hasattr(cog, "state") else {}
    formatted = format_deal_details_result(result=result, stores_map=stores_map)
    
    await send_interaction_message(interaction, formatted)
    return result


# ETAPA 5 — Mostrar resultados con Select para elegir juego
async def search_games_with_select(cog: "Offers", interaction: Interaction, title: str, limit: int = 5):
    """
    Busca juegos y muestra un Select para elegir uno.
    Al seleccionar, muestra precios en todas las tiendas.
    """
    result = await search_games_use_case(title=title, limit=limit)
    
    if result is None:
        await send_interaction_message(interaction, "❌ No se encontraron juegos.")
        return None
    
    # Crear opciones para el Select
    options = [
        discord.SelectOption(
            label=item["name"],
            value=item["game_id"],
            description=f"Mejor precio: ${item['cheapest']}"
        )
        for item in result
    ]
    
    async def on_game_selected(i: Interaction, game_id: str):
        details = await get_game_details_use_case(game_id)

        if details is None:
            await send_interaction_message(i, "❌ Error al obtener detalles.")
            return

        stores_map = cog.state.stores if hasattr(cog, "state") else {}
        formatted = format_game_deals_result(details, stores_map=stores_map)
        await send_interaction_message(i, formatted)

    view = GameSelectView(options=options, on_game_selected=on_game_selected)
    await interaction.response.send_message("Elegí un juego:", view=view, ephemeral=True)
    
    return result
