from ...messages import MSG_PLAYLIST_LIST_EMPTY


class PlaylistListUseCase:
    def execute(self, cog) -> tuple[bool, str]:
        playlists = cog.repo.list_playlists()

        if not playlists:
            return False, MSG_PLAYLIST_LIST_EMPTY

        msg = "\n".join(
            f"- {p['name']} ({p['created_at']})"
            for p in playlists
        )
        return True, msg