from __future__ import annotations

from ...messages import MSG_FAVOURITE_EMPTY, MSG_FAVOURITE_LOAD_APPEND, MSG_FAVOURITE_LOAD_REPLACE


class LoadFavouritesResult:
    def __init__(self, success: bool, message: str, songs_count: int = 0):
        self.success = success
        self.message = message
        self.songs_count = songs_count


class LoadFavouritesUseCase:
    """Load favourite songs into the queue.

    Args:
        replace: If True, replace the current queue. If False, append.
    """
    def execute(self, cog, replace: bool = True) -> LoadFavouritesResult:
        repo = cog.favourite_repo
        songs = repo.list_favourites()

        if not songs:
            return LoadFavouritesResult(success=False, message=MSG_FAVOURITE_EMPTY)

        if replace:
            cog.state.main_queue = songs
            cog.state.queue = songs.copy()
            cog.state.current_index = 0
            cog.state.current_song = None
            message = MSG_FAVOURITE_LOAD_REPLACE
        else:
            cog.state.main_queue.extend(songs)
            cog.state.queue.extend(songs)
            message = MSG_FAVOURITE_LOAD_APPEND.format(count=len(songs))

        return LoadFavouritesResult(success=True, message=message, songs_count=len(songs))