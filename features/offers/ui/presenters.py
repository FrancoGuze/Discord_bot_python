from __future__ import annotations


def format_offers_results(result: list[dict]) -> str:
    return "\n".join(
        [
            f"{i}. {item['title']} | {'🔥 En oferta' if item['isOnSale'] == '1' else '💤 Sin oferta'} | ${item['normalPrice']} → ${item['salePrice']}"
            for i, item in enumerate(result, start=1)
        ]
    )


def format_games_results(result: list[dict]) -> str:
    return "\n".join(
        [
            f"{i}. {item['external']} | Precio más bajo: ${item['cheapest']}"
            for i, item in enumerate(result, start=1)
        ]
    )


def format_games_search_result(result: list[dict]) -> str:
    return "🎮 Resultados:\n" + "\n".join(
        [f"{i}. {item['name']} (${item['cheapest']})" for i, item in enumerate(result, start=1)]
    )


def format_game_deals_result(details: dict, stores_map: dict[str, str]) -> str:
    deals = details.get("deals", [])
    deals_text = "\n".join(
        [
            f"  {i}. {get_store_name(d.get('storeID'), stores_map)}: ${d['price']}"
            for i, d in enumerate(deals[:10], start=1)
        ]
    )
    return f"**{details['title']}**\n💰 Precios:\n{deals_text}"


def get_store_name(store_id: str | None, stores_map: dict[str, str]) -> str:
    if not store_id:
        return "Store desconocida"
    return stores_map.get(str(store_id), f"Store {store_id}")


def format_deal_details_result(result: dict, stores_map: dict[str, str]) -> str:
    info = result.get("gameInfo", {})
    cheaper_stores = result.get("cheaperStores", [])
    cheapest_price = result.get("cheapestPrice", {})

    title = info.get("name", "Unknown")
    store_id = info.get("storeID")
    sale_price = info.get("salePrice", "N/A")
    retail_price = info.get("retailPrice", "N/A")
    steam_rating_text = info.get("steamRatingText", "N/A")
    steam_rating = info.get("steamRatingPercent", "N/A")
    metacritic = info.get("metacriticScore", "N/A")

    best_price = cheapest_price.get("price", "N/A")
    store_name = get_store_name(store_id, stores_map)

    stores_text = ""
    if cheaper_stores:
        stores_text = "\n🔎 Otras tiendas:\n" + "\n".join(
            [
                f"  • {get_store_name(s.get('storeID'), stores_map)}: ${s.get('price')}"
                for s in cheaper_stores[:3]
            ]
        )

    formatted = f"**{title}**\n"
    formatted += f"💰 ~~${retail_price}~~ → **${sale_price}**\n"
    formatted += f"🏪 Tienda: {store_name}\n"
    formatted += f"📉 Mejor precio: ${best_price}\n"
    formatted += f"🧊 Metacritic: {metacritic} | 🎮 Steam: {steam_rating_text} ({steam_rating}%)\n"
    formatted += stores_text
    return formatted
