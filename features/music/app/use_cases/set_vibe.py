from dataclasses import dataclass

from ...messages import MSG_VIBE_SET, MSG_VIBE_TOO_LONG


VIBE_MAX_LENGTH = 100


@dataclass
class SetVibeResult:
    success: bool
    message: str


class SetVibeUseCase:
    """Sets or updates a user's vibe preference.

    The vibe is persisted to SQLite via VibeRepository and cached
    in PlayerState.user_vibes for fast access during recommendations.
    """

    def execute(self, cog, user_id: int, vibe: str) -> SetVibeResult:
        vibe = vibe.strip()

        if not vibe:
            # Empty vibe means clear — delegate to ClearVibeUseCase logic
            return SetVibeResult(success=False, message="Vibe vacío. Usá /clear_vibe para eliminarlo.")

        if len(vibe) > VIBE_MAX_LENGTH:
            return SetVibeResult(
                success=False,
                message=MSG_VIBE_TOO_LONG,
            )

        # Persist to SQLite
        cog.vibe_repo.set_vibe(user_id, vibe)

        # Cache in memory
        cog.state.user_vibes[user_id] = vibe

        return SetVibeResult(
            success=True,
            message=MSG_VIBE_SET.format(vibe=vibe),
        )