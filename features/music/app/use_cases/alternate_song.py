from __future__ import annotations

from discord import Interaction

from ...messages import (
    MSG_PAUSE_RESULT_IDLE,
    MSG_PAUSE_RESULT_PAUSED,
    MSG_PAUSE_RESULT_RESUMED,
    MSG_PAUSE_RESULT_UNAVAILABLE,
)
from ...domain.transport import PauseResumeResult
from ..validators import validate_and_respond


class AlternateSongUseCase:
    async def execute(self, cog, interaction: Interaction) -> tuple[bool, str | None]:
        valid, vc = await validate_and_respond(interaction)
        if not valid:
            return False, None

        result = cog.player.pause_resume_song(vc)
        result_message = {
            PauseResumeResult.PAUSED: MSG_PAUSE_RESULT_PAUSED,
            PauseResumeResult.RESUMED: MSG_PAUSE_RESULT_RESUMED,
            PauseResumeResult.IDLE: MSG_PAUSE_RESULT_IDLE,
            PauseResumeResult.UNAVAILABLE: MSG_PAUSE_RESULT_UNAVAILABLE,
        }[result]
        return True, result_message
