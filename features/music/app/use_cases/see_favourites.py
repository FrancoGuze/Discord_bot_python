from ...messages import MSG_FAVOURITE_EMPTY


class SeeFavouritesUseCase:
    def execute(self, cog) -> tuple[bool, str]:
        favourites = cog.favourite_repo.list_favourites()

        if not favourites:
            return False, MSG_FAVOURITE_EMPTY

        msg = "\n".join(
            f"{i}. {song['uploader']} - {song['title']}"
            for i, song in enumerate(favourites, start=1)
        )
        return True, msg