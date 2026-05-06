from __future__ import annotations

from ..infrastructure.cheapshark_client import fetch_stores, get_game_details, search_games


async def search_games_use_case(title: str, limit: int = 5) -> list | None:
    """Busca juegos y retorna un payload más simple para UI."""
    result = await search_games(title=title, limit=limit)
    if result is None:
        return None

    return [
        {
            "name": item.get("external"),
            "game_id": item.get("gameID"),
            "cheapest": item.get("cheapest"),
            "thumb": item.get("thumb"),
        }
        for item in result
    ]


async def get_game_details_use_case(game_id: str) -> dict | None:
    """Obtiene detalles y ordena deals por precio ascendente."""
    result = await get_game_details(game_id=game_id)
    if result is None:
        return None

    info = result.get("info", {})
    deals = result.get("deals", [])
    sorted_deals = sorted(deals, key=lambda x: float(x.get("price", "999")), reverse=False)

    return {
        "title": info.get("title"),
        "game_id": info.get("gameID"),
        "deals": sorted_deals,
    }


async def get_stores_map_use_case(active_only: bool = False) -> dict[str, str] | None:
    """Retorna mapping storeID -> storeName."""
    stores = await fetch_stores()
    if stores is None:
        return None

    filtered = [s for s in stores if s.get("isActive") == 1] if active_only else stores
    return {str(store.get("storeID")): str(store.get("storeName")) for store in filtered if store.get("storeID") and store.get("storeName")}
