from __future__ import annotations

from features.offers.constants import TRUSTED_STORES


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


def is_trusted_store(store_id: str | None, stores_map: dict[str, str]) -> bool:
    store_name = get_store_name(store_id, stores_map)
    return store_name in TRUSTED_STORES


def format_game_deals_result(details: dict, stores_map: dict[str, str], limit: int = 10) -> str:
    deals = details.get("deals", [])
    
    # Separar trusted stores del resto
    trusted_deals = []
    other_deals = []
    
    for deal in deals:
        store_id = deal.get("storeID")
        if is_trusted_store(store_id, stores_map):
            trusted_deals.append(deal)
        else:
            other_deals.append(deal)
    
    # Formatear trusted deals primero
    def format_deal(d: dict, idx: int) -> str:
        store_id = d.get("storeID")
        store_name = get_store_name(store_id, stores_map)
        is_trusted = is_trusted_store(store_id, stores_map)
        icon = "⭐" if is_trusted else "•"
        return f"  {icon} {store_name}: ${d['price']}"
    
    # Combinar: trusted primero, luego otros (ambos ordenados por precio)
    all_formatted = []
    
    # Trusted stores (ordenados por precio)
    sorted_trusted = sorted(trusted_deals, key=lambda x: float(x.get("price", "999")), reverse=False)
    for i, d in enumerate(sorted_trusted, start=1):
        all_formatted.append(format_deal(d, i))
    
    # Otros stores
    sorted_others = sorted(other_deals, key=lambda x: float(x.get("price", "999")), reverse=False)
    for i, d in enumerate(sorted_others, start=len(sorted_trusted) + 1):
        all_formatted.append(format_deal(d, i))
    
    # Unir con el límite
    formatted_lines = all_formatted[:limit]
    deals_text = "\n".join(formatted_lines)
    
    # Agregar info de cuántos hay de cada tipo
    trusted_count = len(trusted_deals)
    others_count = len(other_deals)
    total_info = f"({trusted_count}⭐ favoritas, {others_count} otras)" if others_count else f"({trusted_count}⭐)"
    
    return f"**{details['title']}**\n💰 Precios {total_info}:\n{deals_text}"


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
