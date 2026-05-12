from dataclasses import dataclass

from ...messages import MSG_PLAYLIST_LOADED_APPEND, MSG_PLAYLIST_LOADED_REPLACE, MSG_PLAYLIST_NOT_FOUND


@dataclass
class PlaylistLoadResult:
    success: bool
    message: str


class PlaylistLoadUseCase:
    def execute(self, cog, name: str, replace: bool) -> PlaylistLoadResult:
        songs = cog.repo.load_playlist(name)

        if songs is None:
            return PlaylistLoadResult(success=False, message=MSG_PLAYLIST_NOT_FOUND)

        if replace:
            cog.state.main_queue = songs
            cog.state.queue = songs.copy()
        else:
            cog.state.main_queue.extend(songs)
            cog.state.queue.extend(songs)

        msg = MSG_PLAYLIST_LOADED_REPLACE if replace else MSG_PLAYLIST_LOADED_APPEND
        return PlaylistLoadResult(success=True, message=msg)