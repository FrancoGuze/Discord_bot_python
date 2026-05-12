from __future__ import annotations

from discord import Interaction

from ...messages import MSG_NO_ACTIVE_PLAYBACK, MSG_SKIPPED, MSG_TRANSPORT_UNAVAILABLE
from ...domain.transport import TransportResult
from ..validators import validate_and_respond


class SkipSongUseCase:
    async def execute(self, cog, interaction: Interaction) -> tuple[bool, str | None]:
        valid, vc = await validate_and_respond(interaction)
        if not valid:
            return False, None

        result = await cog.player.play_next(vc)
        result_message = {
            TransportResult.ADVANCED: MSG_SKIPPED,
            TransportResult.NO_ACTIVE_PLAYBACK: MSG_NO_ACTIVE_PLAYBACK,
            TransportResult.UNAVAILABLE: MSG_TRANSPORT_UNAVAILABLE,
            TransportResult.REWOUND: MSG_SKIPPED,
        }[result]
        return True, result_message
