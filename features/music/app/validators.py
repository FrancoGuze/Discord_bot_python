from __future__ import annotations

import discord
from discord import Interaction

from shared.discord.responders import send_interaction_message

from ..types import IsBotInVc, IsUserInVc


def is_user_in_vc(interaction: Interaction) -> IsUserInVc:
    if not interaction.user.voice or not interaction.user.voice.channel:
        return {"user_in_vc": False, "channel": None}
    return {"user_in_vc": True, "channel": interaction.user.voice.channel}


def is_bot_in_vc(interaction: Interaction) -> IsBotInVc:
    vc = interaction.guild.voice_client if interaction.guild else None
    if not vc:
        return {"bot_in_vc": False, "channel": None}
    return {"bot_in_vc": True, "channel": vc.channel}


def validate_interaction(interaction: Interaction) -> tuple[bool, str | discord.VoiceClient]:
    vc = interaction.guild.voice_client if interaction.guild else None
    bot_check = is_bot_in_vc(interaction)
    user_check = is_user_in_vc(interaction)

    if not user_check["user_in_vc"]:
        return False, "Debes estar en un canal de voz"

    if not vc or not bot_check["bot_in_vc"]:
        return False, "El bot no está activo"

    if user_check["channel"].id != bot_check["channel"].id:
        return False, "Debes estar en el mismo canal que el bot"

    return True, vc


async def validate_and_respond(interaction: Interaction) -> tuple[bool, discord.VoiceClient | None]:
    """Validate interaction and respond with error message if invalid.
    Returns (valid, voice_client)."""
    valid, result = validate_interaction(interaction)
    if not valid:
        await send_interaction_message(interaction, result, ephemeral=True)
        return False, None
    return True, result


def validate_vc(interaction: Interaction) -> tuple[bool, discord.VoiceClient | None, str]:
    """Pure validation — no Discord response. Returns (valid, voice_client, error_message).
    The caller is responsible for responding to the interaction."""
    valid, result = validate_interaction(interaction)
    if not valid:
        # result is an error message string
        return False, None, result
    # result is the voice client
    return True, result, ""


def validate_playback_active(vc: discord.VoiceClient | None) -> bool:
    """Check that the voice client is actively playing or paused."""
    if not vc:
        return False
    return vc.is_playing() or vc.is_paused()
