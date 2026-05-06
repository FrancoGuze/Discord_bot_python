"""Compat layer: mantener imports existentes durante la migración."""

from .cheapshark_client import (
    fetch_deal_details,
    fetch_deals,
    fetch_stores,
    get_game_details,
    search_games,
)

__all__ = [
    "search_games",
    "get_game_details",
    "fetch_deal_details",
    "fetch_stores",
    "fetch_deals",
]
