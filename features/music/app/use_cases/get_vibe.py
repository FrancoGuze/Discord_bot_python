from dataclasses import dataclass

from ...messages import MSG_VIBE_CURRENT, MSG_VIBE_NOT_SET


@dataclass
class GetVibeResult:
    success: bool
    message: str
    vibe: str | None = None


class GetVibeUseCase:
    """Retrieves a user's vibe preference.

    Checks memory cache first (PlayerState.user_vibes), then falls
    back to SQLite (VibeRepository) and caches the result.
    """

    def execute(self, cog, user_id: int) -> GetVibeResult:
        # Check memory cache first
        vibe = cog.state.user_vibes.get(user_id)

        if vibe is None:
            # Fallback to SQLite
            vibe = cog.vibe_repo.get_vibe(user_id)
            if vibe:
                # Cache for next time
                cog.state.user_vibes[user_id] = vibe

        if vibe is None:
            return GetVibeResult(
                success=False,
                message=MSG_VIBE_NOT_SET,
                vibe=None,
            )

        return GetVibeResult(
            success=True,
            message=MSG_VIBE_CURRENT.format(vibe=vibe),
            vibe=vibe,
        )