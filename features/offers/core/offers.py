from __future__ import annotations

from .use_cases import (
    get_game_details_use_case,
    get_stores_map_use_case,
    search_games_use_case,
)


class OffersService:
    """Servicio de aplicación para la feature Offers."""

    async def search_games(self, title: str, limit: int = 5) -> list | None:
        return await search_games_use_case(title=title, limit=limit)

    async def get_game_details(self, game_id: str) -> dict | None:
        return await get_game_details_use_case(game_id=game_id)

    async def get_stores_map(self, active_only: bool = False) -> dict[str, str] | None:
        return await get_stores_map_use_case(active_only=active_only)
