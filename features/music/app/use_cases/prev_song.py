from __future__ import annotations

from discord import Interaction

from ...messages import MSG_NO_ACTIVE_PLAYBACK, MSG_PREV, MSG_TRANSPORT_UNAVAILABLE
from ...domain.transport import TransportResult
from ..validators import validate_and_respond


class PrevSongUseCase:
    async def execute(self, cog, interaction: Interaction) -> tuple[bool, str | None]:
        valid, vc = await validate_and_respond(interaction)
        if not valid:
            return False, None

        result = await cog.player.play_prev(vc)
        result_message = {
            TransportResult.REWOUND: MSG_PREV,
            TransportResult.NO_ACTIVE_PLAYBACK: MSG_NO_ACTIVE_PLAYBACK,
            TransportResult.UNAVAILABLE: MSG_TRANSPORT_UNAVAILABLE,
            TransportResult.ADVANCED: MSG_PREV,
        }[result]
        return True, result_message
