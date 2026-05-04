from __future__ import annotations

from discord import Interaction

from shared.discord.responders import send_interaction_message
from ..constants import (
    MSG_BOT_REMOVED,
    MSG_BOT_STARTED,
    MSG_LOOP_OFF,
    MSG_LOOP_ON,
    MSG_NO_RESULTS,
    MSG_PLAYLIST_EMPTY,
    MSG_NO_ACTIVE_PLAYBACK,
    MSG_PREV,
    MSG_SELECT_ADD,
    MSG_SELECT_REMOVE,
    MSG_SHUFFLE_OFF,
    MSG_SHUFFLE_ON,
    MSG_SKIPPED,
    MSG_START_REQUIRES_VC,
    MSG_TRANSPORT_UNAVAILABLE,
    MSG_PAUSE_RESULT_IDLE,
    MSG_PAUSE_RESULT_PAUSED,
    MSG_PAUSE_RESULT_RESUMED,
    MSG_PAUSE_RESULT_UNAVAILABLE,
    MSG_UNEXPECTED_ERROR,
)
from ..types import PauseResumeResult, TransportResult
from .views import OptionsMusicView, PlayerView


async def see_playlist(cog, interaction: Interaction):
    if not cog.state.queue:
        await interaction.response.send_message(MSG_PLAYLIST_EMPTY)
        return
    msg = "\n".join(f"{i}. {video['uploader']} - {video['title']}" for i, video in enumerate(cog.state.queue, start=1))
    await interaction.response.send_message(msg)


async def search_and_add(cog, interaction: Interaction, music: str):
    try:
        await interaction.response.defer()
        search_list = await cog.player.search_youtube(music)
        if not search_list:
            await interaction.followup.send(MSG_NO_RESULTS)
            return
        view = OptionsMusicView(options_list=search_list, cog=cog, add=True)
        await interaction.followup.send(MSG_SELECT_ADD, view=view)
    except Exception as e:
        print(f"[MUSIC/SEARCH_AND_ADD/ERROR] {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def remove_song(cog, interaction: Interaction):
    try:
        await interaction.response.defer()
        delete_options = cog.state.main_queue.copy()
        view = OptionsMusicView(options_list=delete_options, cog=cog, add=False)
        await interaction.followup.send(MSG_SELECT_REMOVE, view=view)
    except Exception as e:
        print(f"[MUSIC/REMOVE_SONG/ERROR] {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def remove_bot_from_vc(cog, interaction: Interaction):
    vc = interaction.guild.voice_client
    await cog.remove_bot(vc=vc, interaction=interaction)
    cog.state.queue = []
    cog.state.main_queue = []
    cog.state.current_index = 0
    cog.state.next_song_in_queue = None
    await interaction.response.send_message(MSG_BOT_REMOVED)


async def start_music(cog, interaction: Interaction):
    try:
        await interaction.response.defer()
        cog.state.player_channel = interaction.channel
        vc = interaction.guild.voice_client
        user_check = cog.is_user_in_vc(interaction)
        if not user_check["user_in_vc"]:
            await send_interaction_message(interaction, MSG_START_REQUIRES_VC, ephemeral=True)
            return
        if not vc:
            vc = await cog.add_move_bot(user_check["channel"])

        await cog.player.play_current(vc, cog.player.build_player_embed, lambda: PlayerView(cog))
        await send_interaction_message(interaction, MSG_BOT_STARTED, ephemeral=True)
    except Exception as e:
        print(f"[MUSIC/START_MUSIC/ERROR] {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def skip_song(cog, interaction: Interaction):
    await interaction.response.defer()
    valid, vc = await cog.validate_and_respond(interaction)
    if not valid:
        return
    result = await cog.player.play_next(vc)
    result_message = {
        TransportResult.ADVANCED: MSG_SKIPPED,
        TransportResult.NO_ACTIVE_PLAYBACK: MSG_NO_ACTIVE_PLAYBACK,
        TransportResult.UNAVAILABLE: MSG_TRANSPORT_UNAVAILABLE,
        TransportResult.REWOUND: MSG_SKIPPED,
    }[result]
    await interaction.followup.send(result_message)


async def prev_song(cog, interaction: Interaction):
    await interaction.response.defer()
    valid, vc = await cog.validate_and_respond(interaction)
    if not valid:
        return
    result = await cog.player.play_prev(vc)
    result_message = {
        TransportResult.REWOUND: MSG_PREV,
        TransportResult.NO_ACTIVE_PLAYBACK: MSG_NO_ACTIVE_PLAYBACK,
        TransportResult.UNAVAILABLE: MSG_TRANSPORT_UNAVAILABLE,
        TransportResult.ADVANCED: MSG_PREV,
    }[result]
    await interaction.followup.send(result_message)


async def alternate_loop(cog, interaction: Interaction, set_loop_state: bool):
    cog.state.loop = set_loop_state
    msg = MSG_LOOP_ON if set_loop_state else MSG_LOOP_OFF
    await interaction.response.send_message(msg)


async def alternate_shuffle(cog, interaction: Interaction, set_shuffle_state: bool):
    cog.state.shuffle = set_shuffle_state
    cog.player.rebuild_queue(do_shuffle=set_shuffle_state)
    msg = MSG_SHUFFLE_ON if set_shuffle_state else MSG_SHUFFLE_OFF
    await interaction.response.send_message(msg)


async def alternate_song(cog, interaction: Interaction):
    valid, vc = await cog.validate_and_respond(interaction)
    if not valid:
        return
    result = cog.player.pause_resume_song(vc)
    result_message = {
        PauseResumeResult.PAUSED: MSG_PAUSE_RESULT_PAUSED,
        PauseResumeResult.RESUMED: MSG_PAUSE_RESULT_RESUMED,
        PauseResumeResult.IDLE: MSG_PAUSE_RESULT_IDLE,
        PauseResumeResult.UNAVAILABLE: MSG_PAUSE_RESULT_UNAVAILABLE,
    }[result]
    await interaction.response.send_message(result_message)
