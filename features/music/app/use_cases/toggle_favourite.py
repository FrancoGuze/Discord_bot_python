from __future__ import annotations

from ...domain.transport import FavouriteResult
from ...messages import (
    MSG_FAVOURITE_ADDED,
    MSG_FAVOURITE_ALREADY_EXISTS,
    MSG_FAVOURITE_NO_SONG,
    MSG_FAVOURITE_NOT_FOUND,
    MSG_FAVOURITE_REMOVED,
)


class ToggleFavouriteUseCase:
    """Toggle favourite status of the current song.

    If the song is not favourited, add it.
    If the song is already favourited, remove it.
    Returns (FavouriteResult, feedback_message).
    """
    def execute(self, cog) -> tuple[FavouriteResult, str]:
        current_song = cog.state.current_song
        if not current_song or not current_song.get("url"):
            return FavouriteResult.NO_SONG, MSG_FAVOURITE_NO_SONG

        youtube_id = current_song.get("id", "")
        repo = cog.favourite_repo

        if repo.is_favourited(youtube_id):
            # Remove from favourites
            removed = repo.remove_favourite(youtube_id)
            if removed:
                return FavouriteResult.REMOVED, MSG_FAVOURITE_REMOVED
            return FavouriteResult.NOT_FOUND, MSG_FAVOURITE_NOT_FOUND
        else:
            # Add to favourites
            added = repo.add_favourite(current_song)
            if added:
                return FavouriteResult.ADDED, MSG_FAVOURITE_ADDED
            return FavouriteResult.ALREADY_EXISTS, MSG_FAVOURITE_ALREADY_EXISTS