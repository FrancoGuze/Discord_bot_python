from ...messages import MSG_PLAYLIST_EMPTY


class SeePlaylistUseCase:
    def execute(self, cog) -> tuple[bool, str]:
        if not cog.state.queue:
            return False, MSG_PLAYLIST_EMPTY

        msg = "\n".join(
            f"{i}. {video['uploader']} - {video['title']}"
            for i, video in enumerate(cog.state.queue, start=1)
        )
        return True, msg