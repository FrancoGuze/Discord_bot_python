from typing import Literal, TypedDict
from dataclasses import dataclass, field
from enum import Enum

Mode = Literal["offers", "games"]


class OfferDeal(TypedDict):
    internalName: str
    title: str
    metacriticLink: str | None
    dealID: str
    storeID: str
    gameID: str
    salePrice: str
    normalPrice: str
    isOnSale: str
    savings: str
    metacriticScore: str
    steamRatingText: str
    steamRatingPercent: str
    steamRatingCount: str
    steamAppID: str | None
    releaseDate: int
    lastChange: int
    dealRating: str
    thumb: str


class GameInfo(TypedDict):
    gameID: str
    steamAppID: str | None
    cheapest: str
    cheapestDealID: str
    external: str
    internalName: str
    thumb: str


class Store(TypedDict):
    storeID: str
    storeName: str
    isActive: int
    images: dict


class GameDeal(TypedDict):
    storeID: str
    dealID: str
    price: str
    retailPrice: str


class GameDetails(TypedDict):
    gameID: str
    title: str
    cheapestPrice: str
    deals: list[GameDeal]


class OffersStatus(str, Enum):
    IDLE = "idle"
    SEARCHING = "searching"
    SELECTING = "selecting"


@dataclass
class OffersState:
    """Estado interno del Offers cog."""
    status: OffersStatus = OffersStatus.IDLE
    stores: dict[str, str] = field(default_factory=dict)  # storeID -> storeName
    last_search: list[GameInfo] = field(default_factory=list)
    last_title: str = ""
