from dataclasses import dataclass


@dataclass
class RejectedPrepareResult:
    has_songs: bool
    songs: list[dict] | None = None


class PrepareUnbanRejectedUseCase:
    def execute(self, cog) -> RejectedPrepareResult:
        rejected = cog.rejected_repo.list_all()

        if not rejected:
            return RejectedPrepareResult(has_songs=False)

        return RejectedPrepareResult(
            has_songs=True,
            songs=rejected,
        )
