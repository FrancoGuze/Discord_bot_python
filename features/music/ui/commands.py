from __future__ import annotations

import asyncio
from discord import Interaction
from discord import app_commands
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from features.music.cog import Music
from shared.discord.responders import send_interaction_message
from ..constants import (
    MSG_BOT_REMOVED,
    MSG_BOT_STARTED,
    MSG_DB_INIT_SUCCESS,
    MSG_LOOP_OFF,
    MSG_LOOP_ON,
    MSG_NO_RESULTS,
    MSG_PLAYLIST_DELETED,
    MSG_PLAYLIST_EMPTY,
    MSG_PLAYLIST_EXISTS,
    MSG_PLAYLIST_LIST_EMPTY,
    MSG_PLAYLIST_LOADED_APPEND,
    MSG_PLAYLIST_LOADED_REPLACE,
    MSG_PLAYLIST_MAIN_QUEUE_EMPTY,
    MSG_PLAYLIST_NOT_FOUND,
    MSG_PLAYLIST_SAVED,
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


async def see_playlist(cog:"Music", interaction: Interaction):
    print(f"[SEE_PLAYLIST] Init")
    if not cog.state.queue:
        print(f"[SEE_PLAYLIST] Done: empty queue")
        await interaction.response.send_message(MSG_PLAYLIST_EMPTY)
        return
    msg = "\n".join(f"{i}. {video['uploader']} - {video['title']}" for i, video in enumerate(cog.state.queue, start=1))
    print(f"[SEE_PLAYLIST] Done: {len(cog.state.queue)} songs")
    await interaction.response.send_message(msg)


async def search_and_add(cog:"Music", interaction: Interaction, music: str):
    print(f"[SEARCH_AND_ADD] Init")
    try:
        await interaction.response.defer()
        search_list = await cog.player.search_youtube(music)
        if not search_list:
            print(f"[SEARCH_AND_ADD] Done: no results")
            await interaction.followup.send(MSG_NO_RESULTS)
            return
        view = OptionsMusicView(options_list=search_list, cog=cog, add=True)
        print(f"[SEARCH_AND_ADD] Done: {len(search_list)} results")
        await interaction.followup.send(MSG_SELECT_ADD, view=view)
    except Exception as e:
        print(f"[SEARCH_AND_ADD] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def remove_song(cog:"Music", interaction: Interaction):
    print(f"[REMOVE_SONG] Init")
    try:
        await interaction.response.defer()
        delete_options = cog.state.main_queue.copy()
        view = OptionsMusicView(options_list=delete_options, cog=cog, add=False)
        print(f"[REMOVE_SONG] Done: {len(delete_options)} options")
        await interaction.followup.send(MSG_SELECT_REMOVE, view=view)
    except Exception as e:
        print(f"[REMOVE_SONG] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def remove_bot_from_vc(cog:"Music", interaction: Interaction):
    print(f"[REMOVE_BOT_FROM_VC] Init")
    vc = interaction.guild.voice_client
    await cog.remove_bot(vc=vc, interaction=interaction)
    cog.state.queue = []
    cog.state.main_queue = []
    cog.state.current_index = 0
    # ETAPA 7: Limpiar current_song y is_skipping
    cog.state.current_song = None
    cog.state.is_skipping = False
    cog.state.next_song_in_queue = None
    print(f"[REMOVE_BOT_FROM_VC] Done: cleared state")
    await interaction.response.send_message(MSG_BOT_REMOVED)


async def start_music(cog:"Music", interaction: Interaction):
    print(f"[START_MUSIC] Init")
    try:
        await interaction.response.defer()
        cog.state.player_channel = interaction.channel
        vc = interaction.guild.voice_client
        user_check = cog.is_user_in_vc(interaction)
        if not user_check["user_in_vc"]:
            print(f"[START_MUSIC] Done: user not in vc")
            await send_interaction_message(interaction, MSG_START_REQUIRES_VC, ephemeral=True)
            return
        if not vc:
            vc = await cog.add_move_bot(user_check["channel"])

        await cog.player.play_current(vc, cog.player.build_player_embed, lambda: PlayerView(cog))
        print(f"[START_MUSIC] Done: started playback")
        await send_interaction_message(interaction, MSG_BOT_STARTED, ephemeral=True)
    except Exception as e:
        print(f"[START_MUSIC] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def skip_song(cog:"Music", interaction: Interaction):
    print(f"[SKIP_SONG] Init")
    await interaction.response.defer()
    valid, vc = await cog.validate_and_respond(interaction)
    if not valid:
        print(f"[SKIP_SONG] Done: not valid")
        return
    result = await cog.player.play_next(vc)
    result_message = {
        TransportResult.ADVANCED: MSG_SKIPPED,
        TransportResult.NO_ACTIVE_PLAYBACK: MSG_NO_ACTIVE_PLAYBACK,
        TransportResult.UNAVAILABLE: MSG_TRANSPORT_UNAVAILABLE,
        TransportResult.REWOUND: MSG_SKIPPED,
    }[result]
    print(f"[SKIP_SONG] Done: result={result}")
    await interaction.followup.send(result_message)


async def prev_song(cog:"Music", interaction: Interaction):
    print(f"[PREV_SONG] Init")
    await interaction.response.defer()
    valid, vc = await cog.validate_and_respond(interaction)
    if not valid:
        print(f"[PREV_SONG] Done: not valid")
        return
    result = await cog.player.play_prev(vc)
    result_message = {
        TransportResult.REWOUND: MSG_PREV,
        TransportResult.NO_ACTIVE_PLAYBACK: MSG_NO_ACTIVE_PLAYBACK,
        TransportResult.UNAVAILABLE: MSG_TRANSPORT_UNAVAILABLE,
        TransportResult.ADVANCED: MSG_PREV,
    }[result]
    print(f"[PREV_SONG] Done: result={result}")
    await interaction.followup.send(result_message)


async def alternate_loop(cog:"Music", interaction: Interaction, set_loop_state: bool):
    print(f"[ALTERNATE_LOOP] Init")
    cog.state.loop = set_loop_state
    msg = MSG_LOOP_ON if set_loop_state else MSG_LOOP_OFF
    print(f"[ALTERNATE_LOOP] Done: loop={set_loop_state}")
    await interaction.response.send_message(msg)


async def alternate_shuffle(cog:"Music", interaction: Interaction, set_shuffle_state: bool):
    print(f"[ALTERNATE_SHUFFLE] Init")
    cog.state.shuffle = set_shuffle_state
    cog.player.rebuild_queue(do_shuffle=set_shuffle_state)
    msg = MSG_SHUFFLE_ON if set_shuffle_state else MSG_SHUFFLE_OFF
    print(f"[ALTERNATE_SHUFFLE] Done: shuffle={set_shuffle_state}")
    await interaction.response.send_message(msg)


async def alternate_song(cog:"Music", interaction: Interaction):
    print(f"[ALTERNATE_SONG] Init")
    valid, vc = await cog.validate_and_respond(interaction)
    if not valid:
        print(f"[ALTERNATE_SONG] Done: not valid")
        return
    result = cog.player.pause_resume_song(vc)
    result_message = {
        PauseResumeResult.PAUSED: MSG_PAUSE_RESULT_PAUSED,
        PauseResumeResult.RESUMED: MSG_PAUSE_RESULT_RESUMED,
        PauseResumeResult.IDLE: MSG_PAUSE_RESULT_IDLE,
        PauseResumeResult.UNAVAILABLE: MSG_PAUSE_RESULT_UNAVAILABLE,
    }[result]
    print(f"[ALTERNATE_SONG] Done: result={result}")
    await interaction.response.send_message(result_message)


async def playlist_autocomplete(interaction: Interaction, current: str) -> list[app_commands.Choice[str]]:
    """Autocompletado para nombres de playlists."""
    cog = interaction.client.get_cog("Music")
    if not cog:
        return []
    
    print(f"[PLAYLIST_AUTOCOMPLETE] current='{current}', playlists={cog.playlists_list}")
    
    if not current:
        # Si no hay texto, mostrar todas las playlists
        return [app_commands.Choice(name=name, value=name) for name in cog.playlists_list]
    
    # Filtrar por el texto que el usuario está escribiendo
    filtered = [name for name in cog.playlists_list if current.lower() in name.lower()]
    return [app_commands.Choice(name=name, value=name) for name in filtered]


async def playlist_save(cog: "Music", interaction: Interaction, name: str):
    print(f"[PLAYLIST_SAVE] Init: name={name}")
    try:
        if not cog.state.main_queue:
            print(f"[PLAYLIST_SAVE] Done: main_queue empty")
            await interaction.response.send_message(MSG_PLAYLIST_MAIN_QUEUE_EMPTY)
            return
        
        if cog.repo.playlist_exists(name):
            print(f"[PLAYLIST_SAVE] Done: playlist exists")
            await interaction.response.send_message(MSG_PLAYLIST_EXISTS)
            return
        
        success = cog.repo.save_playlist(name, cog.state.main_queue)
        if not success:
            print(f"[PLAYLIST_SAVE] Done: save failed")
            await interaction.response.send_message(MSG_UNEXPECTED_ERROR)
            return
        
        # Actualizar playlists_list en memoria
        cog.playlists_list.append(name)
        print(f"[PLAYLIST_SAVE] Updated playlists_list: {cog.playlists_list}")
        
        print(f"[PLAYLIST_SAVE] Done: saved {len(cog.state.main_queue)} songs")
        await interaction.response.send_message(MSG_PLAYLIST_SAVED)
    except Exception as e:
        print(f"[PLAYLIST_SAVE] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def playlist_load(cog: "Music", interaction: Interaction, name: str, replace: bool):
    print(f"[PLAYLIST_LOAD] Init: name={name}, replace={replace}")
    try:
        songs = cog.repo.load_playlist(name)
        
        if songs is None:
            print(f"[PLAYLIST_LOAD] Done: not found")
            await interaction.response.send_message(MSG_PLAYLIST_NOT_FOUND)
            return
        
        if replace:
            cog.state.main_queue = songs
            cog.state.queue = songs.copy()
        else:
            cog.state.main_queue.extend(songs)
            cog.state.queue.extend(songs)

        # Trigger: verificar si se necesitan recomendaciones IA
        remaining = len(cog.state.queue) - 1 - cog.state.current_index
        if cog.state.generate_ai_recommendations and remaining <= 3:
            asyncio.create_task(cog.player.recommendation_service.ensure_recommendations(
                count=3,
                min_user_songs_required=3,
                remaining_songs_threshold=3,
                generation_cooldown_seconds=90,
            ))

        msg = MSG_PLAYLIST_LOADED_REPLACE if replace else MSG_PLAYLIST_LOADED_APPEND
        print(f"[PLAYLIST_LOAD] Done: {len(songs)} songs loaded")
        await interaction.response.send_message(msg)
    except Exception as e:
        print(f"[PLAYLIST_LOAD] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def playlist_delete(cog: "Music", interaction: Interaction, name: str):
    print(f"[PLAYLIST_DELETE] Init: name={name}")
    try:
        success = cog.repo.delete_playlist(name)
        
        if not success:
            print(f"[PLAYLIST_DELETE] Done: not found")
            await interaction.response.send_message(MSG_PLAYLIST_NOT_FOUND)
            return
        
        # Actualizar playlists_list en memoria
        cog.playlists_list.remove(name)
        print(f"[PLAYLIST_DELETE] Updated playlists_list: {cog.playlists_list}")
        
        print(f"[PLAYLIST_DELETE] Done: deleted")
        await interaction.response.send_message(MSG_PLAYLIST_DELETED)
    except Exception as e:
        print(f"[PLAYLIST_DELETE] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def playlist_list(cog: "Music", interaction: Interaction):
    print(f"[PLAYLIST_LIST] Init")
    try:
        playlists = cog.repo.list_playlists()
        
        if not playlists:
            print(f"[PLAYLIST_LIST] Done: empty")
            await interaction.response.send_message(MSG_PLAYLIST_LIST_EMPTY)
            return
        
        msg = "\n".join(
            f"- {p['name']} ({p['created_at']})"
            for p in playlists
        )
        print(f"[PLAYLIST_LIST] Done: {len(playlists)} playlists")
        await interaction.response.send_message(msg)
    except Exception as e:
        print(f"[PLAYLIST_LIST] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def db_init(cog: "Music", interaction: Interaction):
    print(f"[DB_INIT] Init")
    try:
        cog.repo.tables_creation()
        print(f"[DB_INIT] Done")
        await interaction.response.send_message(MSG_DB_INIT_SUCCESS)
    except Exception as e:
        print(f"[DB_INIT] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)

