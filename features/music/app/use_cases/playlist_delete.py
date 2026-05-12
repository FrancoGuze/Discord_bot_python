from dataclasses import dataclass

from ...messages import MSG_PLAYLIST_DELETED, MSG_PLAYLIST_NOT_FOUND


@dataclass
class PlaylistDeleteResult:
    success: bool
    message: str


class PlaylistDeleteUseCase:
    def execute(self, cog, name: str) -> PlaylistDeleteResult:
        success = cog.repo.delete_playlist(name)

        if not success:
            return PlaylistDeleteResult(success=False, message=MSG_PLAYLIST_NOT_FOUND)

        cog.playlists_list.remove(name)
        return PlaylistDeleteResult(success=True, message=MSG_PLAYLIST_DELETED)