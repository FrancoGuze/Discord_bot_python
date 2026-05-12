from dataclasses import dataclass

from ...messages import MSG_PLAYLIST_EXISTS, MSG_PLAYLIST_MAIN_QUEUE_EMPTY, MSG_PLAYLIST_SAVED, MSG_UNEXPECTED_ERROR


@dataclass
class PlaylistSaveResult:
    success: bool
    message: str


class PlaylistSaveUseCase:
    def execute(self, cog, name: str) -> PlaylistSaveResult:
        if not cog.state.main_queue:
            return PlaylistSaveResult(success=False, message=MSG_PLAYLIST_MAIN_QUEUE_EMPTY)

        if cog.repo.playlist_exists(name):
            return PlaylistSaveResult(success=False, message=MSG_PLAYLIST_EXISTS)

        success = cog.repo.save_playlist(name, cog.state.main_queue)
        if not success:
            return PlaylistSaveResult(success=False, message=MSG_UNEXPECTED_ERROR)

        cog.playlists_list.append(name)
        return PlaylistSaveResult(success=True, message=MSG_PLAYLIST_SAVED)