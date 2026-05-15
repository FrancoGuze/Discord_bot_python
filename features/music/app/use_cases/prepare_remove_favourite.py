from dataclasses import dataclass

from ...domain.state import MusicData


@dataclass
class RemoveFavouritePrepareResult:
    has_songs: bool
    songs: list[MusicData] | None = None


class PrepareRemoveFavouriteUseCase:
    def execute(self, cog) -> RemoveFavouritePrepareResult:
        favourites = cog.favourite_repo.list_favourites()

        if not favourites:
            return RemoveFavouritePrepareResult(has_songs=False)

        return RemoveFavouritePrepareResult(
            has_songs=True,
            songs=favourites,
        )