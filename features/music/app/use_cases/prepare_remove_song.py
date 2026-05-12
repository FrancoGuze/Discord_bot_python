from dataclasses import dataclass
from typing import Any

from ...domain.state import MusicData


@dataclass
class RemoveSongPrepareResult:
    has_songs: bool
    songs: list[MusicData] | None = None


class PrepareRemoveSongUseCase:
    def execute(self, cog) -> RemoveSongPrepareResult:
        if not cog.state.main_queue:
            return RemoveSongPrepareResult(has_songs=False)

        return RemoveSongPrepareResult(
            has_songs=True,
            songs=cog.state.main_queue.copy(),
        )