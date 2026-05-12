from dataclasses import dataclass
from typing import Any

from ...domain.state import MusicData


@dataclass
class SearchResult:
    has_results: bool
    results: list[MusicData] | None = None


class SearchAndAddUseCase:
    async def execute(self, cog, query: str) -> SearchResult:
        search_list = await cog.player.search_youtube(query)

        if not search_list:
            return SearchResult(has_results=False)

        return SearchResult(has_results=True, results=search_list)