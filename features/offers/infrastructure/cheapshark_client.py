from __future__ import annotations

from urllib.parse import unquote

import httpx

from ..constants import GAMES_URL, OFFERS_URL, STORES_URL


# async def fetch_offers_games(title: str, url: str, limit: int = 5) -> list | None:
#     if not title or not url:
#         print("Missing param")
#         return None

#     try:
#         async with httpx.AsyncClient() as client:
#             res = await client.get(
#                 url,
#                 params={"title": title, "limit": limit, "pageNumber": "0", "pageSize": limit},
#                 headers={"User-Agent": "Mozilla/5.0"},
#             )
#             if res.status_code != 200:
#                 print(f"Error: status code {res.status_code}")
#                 return None
#             print(res.url)
#             print(res.json())
#             return res.json()
#     except Exception as e:
#         print(f"Error fetching: {e}")
#         return None


async def search_games(title: str, limit: int = 5) -> list | None:
    if not title:
        print("Missing title")
        return None

    try:
        async with httpx.AsyncClient() as client:
            res = await client.get(
                GAMES_URL,
                params={"title": title, "limit": limit},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if res.status_code != 200:
                print(f"Error: status code {res.status_code}")
                return None
            print(res.url)
            print(res.json())
            return res.json()
    except Exception as e:
        print(f"Error fetching: {e}")
        return None


async def get_game_details(game_id: str) -> dict | None:
    if not game_id:
        print("Missing game_id")
        return None

    try:
        async with httpx.AsyncClient() as client:
            res = await client.get(
                GAMES_URL,
                params={"id": game_id},
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if res.status_code != 200:
                print(f"Error: status code {res.status_code}")
                return None
            print(res.url)
            print(res.json())
            return res.json()
    except Exception as e:
        print(f"Error fetching: {e}")
        return None


async def fetch_deal_details(deal_id: str) -> dict | None:
    if not deal_id:
        print("Missing deal_id")
        return None

    deal_id = unquote(deal_id)

    try:
        async with httpx.AsyncClient() as client:
            url = f"{OFFERS_URL}?id={deal_id}"
            print(f"URL: {url}")
            print(f"deal_id: {deal_id}")
            res = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if res.status_code != 200:
                print(f"Error: status code {res.status_code}")
                return None
            print(res.url)
            print(res.json())
            return res.json()
    except Exception as e:
        print(f"Error fetching: {e}")
        return None


async def fetch_stores() -> list | None:
    """Obtiene catálogo de stores desde CheapShark."""
    try:
        async with httpx.AsyncClient() as client:
            res = await client.get(STORES_URL, headers={"User-Agent": "Mozilla/5.0"})
            if res.status_code != 200:
                print(f"Error: status code {res.status_code}")
                return None
            print(res.url)
            print(res.json())
            return res.json()
    except Exception as e:
        print(f"Error fetching stores: {e}")
        return None
