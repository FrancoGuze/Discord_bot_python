from __future__ import annotations

from ...domain.transport import VolumeResult
from ...messages import (
    MSG_VOLUME_DOWN,
    MSG_VOLUME_MAX,
    MSG_VOLUME_MIN,
    MSG_VOLUME_NO_PLAYBACK,
    MSG_VOLUME_SET,
    MSG_VOLUME_UP,
)


class VolumeControlUseCase:
    def execute(
        self,
        cog,
        vc,
        direction: int = 0,
        value: float | None = None,
    ) -> tuple[VolumeResult, str]:
        """Control volume. Pure business logic — no Discord interaction.

        Args:
            cog: The music cog instance.
            vc: The voice client (already validated).
            direction: +1 for up, -1 for down, 0 for absolute set.
            value: Absolute volume 0.0–1.0 (used by slash command).

        Returns:
            Tuple of (VolumeResult, feedback_message).
        """
        result = cog.player.set_volume(vc, direction=direction, value=value)

        if result == VolumeResult.UNAVAILABLE:
            return result, MSG_VOLUME_NO_PLAYBACK
        if result == VolumeResult.IDLE:
            return result, MSG_VOLUME_NO_PLAYBACK
        if result == VolumeResult.ALREADY_MAX:
            return result, MSG_VOLUME_MAX
        if result == VolumeResult.ALREADY_MIN:
            return result, MSG_VOLUME_MIN
        if result == VolumeResult.SET:
            return result, MSG_VOLUME_SET.format(volume=int(cog.state.volume * 100))
        if result == VolumeResult.INCREASED:
            return result, MSG_VOLUME_UP.format(volume=int(cog.state.volume * 100))
        if result == VolumeResult.DECREASED:
            return result, MSG_VOLUME_DOWN.format(volume=int(cog.state.volume * 100))

        return result, MSG_VOLUME_NO_PLAYBACK