from dataclasses import dataclass

from ...messages import MSG_VIBE_CLEARED


@dataclass
class ClearVibeResult:
    success: bool
    message: str


class ClearVibeUseCase:
    """Clears a user's vibe preference from SQLite and memory cache."""

    def execute(self, cog, user_id: int) -> ClearVibeResult:
        # Remove from SQLite
        cog.vibe_repo.clear_vibe(user_id)

        # Remove from memory cache
        cog.state.user_vibes.pop(user_id, None)

        return ClearVibeResult(success=True, message=MSG_VIBE_CLEARED)