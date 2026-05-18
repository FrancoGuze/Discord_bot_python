from __future__ import annotations

import asyncio
import discord
from discord import Interaction
from discord import app_commands
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from features.music.cog import Music
from shared.discord.responders import send_interaction_message
from ..app.use_cases import (
    AlternateLoopUseCase,
    AlternateShuffleUseCase,
    AlternateSongUseCase,
    DbInitUseCase,
    DisconnectUseCase,
    PlaylistDeleteUseCase,
    PlaylistListUseCase,
    PlaylistLoadUseCase,
    PlaylistSaveUseCase,
    PrepareRemoveSongUseCase,
    PrevSongUseCase,
    SearchAndAddUseCase,
    SeePlaylistUseCase,
    SkipSongUseCase,
    StartPlaybackUseCase,
    VolumeControlUseCase,
)
from ..messages import (
    MSG_NO_RESULTS,
    MSG_REJECTED_EMPTY,
    MSG_REJECTED_LIST_TITLE,
    MSG_SELECT_ADD,
    MSG_SELECT_REMOVE,
    MSG_UNEXPECTED_ERROR,
)
from .views import OptionsMusicView


async def see_playlist(cog:"Music", interaction: Interaction):
    print(f"[SEE_PLAYLIST] Init")
    use_case = SeePlaylistUseCase()
    has_songs, result = use_case.execute(cog)
    if not has_songs:
        print(f"[SEE_PLAYLIST] Done: empty queue")
        await interaction.response.send_message(result)
        return
    print(f"[SEE_PLAYLIST] Done: {len(cog.state.queue)} songs")
    await interaction.response.send_message(result)


async def search_and_add(cog:"Music", interaction: Interaction, music: str):
    print(f"[SEARCH_AND_ADD] Init")
    try:
        await interaction.response.defer()
        use_case = SearchAndAddUseCase()
        result = await use_case.execute(cog, music)
        if not result.has_results:
            print(f"[SEARCH_AND_ADD] Done: no results")
            await interaction.followup.send(MSG_NO_RESULTS)
            return
        view = OptionsMusicView(options_list=result.results, cog=cog, add=True)
        print(f"[SEARCH_AND_ADD] Done: {len(result.results)} results")
        await interaction.followup.send(MSG_SELECT_ADD, view=view)
    except Exception as e:
        print(f"[SEARCH_AND_ADD] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def remove_song(cog:"Music", interaction: Interaction):
    print(f"[REMOVE_SONG] Init")
    try:
        await interaction.response.defer()
        use_case = PrepareRemoveSongUseCase()
        result = use_case.execute(cog)
        if not result.has_songs:
            await interaction.followup.send(MSG_SELECT_REMOVE)
            return
        view = OptionsMusicView(options_list=result.songs, cog=cog, add=False)
        print(f"[REMOVE_SONG] Done: {len(result.songs)} options")
        await interaction.followup.send(MSG_SELECT_REMOVE, view=view)
    except Exception as e:
        print(f"[REMOVE_SONG] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def remove_bot_from_vc(cog:"Music", interaction: Interaction):
    print(f"[REMOVE_BOT_FROM_VC] Init")
    use_case = DisconnectUseCase()
    msg = await use_case.execute(cog, interaction)
    print(f"[REMOVE_BOT_FROM_VC] Done: cleared state")
    await interaction.response.send_message(msg)


async def start_music(cog:"Music", interaction: Interaction):
    print(f"[START_MUSIC] Init")
    try:
        await interaction.response.defer()
        use_case = StartPlaybackUseCase()
        success = await use_case.execute(cog, interaction)
        if not success:
            print(f"[START_MUSIC] Done: user not in vc")
            return
        print(f"[START_MUSIC] Done: started playback")
    except Exception as e:
        print(f"[START_MUSIC] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def skip_song(cog:"Music", interaction: Interaction):
    print(f"[SKIP_SONG] Init")
    await interaction.response.defer()
    use_case = SkipSongUseCase()
    success, result_message = await use_case.execute(cog, interaction)
    if not success:
        print(f"[SKIP_SONG] Done: not valid")
        return
    print(f"[SKIP_SONG] Done: sent result message")
    await interaction.followup.send(result_message)


async def prev_song(cog:"Music", interaction: Interaction):
    print(f"[PREV_SONG] Init")
    await interaction.response.defer()
    use_case = PrevSongUseCase()
    success, result_message = await use_case.execute(cog, interaction)
    if not success:
        print(f"[PREV_SONG] Done: not valid")
        return
    print(f"[PREV_SONG] Done: sent result message")
    await interaction.followup.send(result_message)


async def alternate_loop(cog:"Music", interaction: Interaction, set_loop_state: bool):
    print(f"[ALTERNATE_LOOP] Init")
    use_case = AlternateLoopUseCase()
    msg = await use_case.execute(cog, set_loop_state)
    print(f"[ALTERNATE_LOOP] Done: loop={set_loop_state}")
    await interaction.response.send_message(msg)


async def alternate_shuffle(cog:"Music", interaction: Interaction, set_shuffle_state: bool):
    print(f"[ALTERNATE_SHUFFLE] Init")
    use_case = AlternateShuffleUseCase()
    msg = await use_case.execute(cog, set_shuffle_state)
    print(f"[ALTERNATE_SHUFFLE] Done: shuffle={set_shuffle_state}")
    await interaction.response.send_message(msg)


async def alternate_song(cog:"Music", interaction: Interaction):
    print(f"[ALTERNATE_SONG] Init")
    use_case = AlternateSongUseCase()
    success, result_message = await use_case.execute(cog, interaction)
    if not success:
        print(f"[ALTERNATE_SONG] Done: not valid")
        return
    print(f"[ALTERNATE_SONG] Done: sent result message")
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
    use_case = PlaylistSaveUseCase()
    result = use_case.execute(cog, name)
    print(f"[PLAYLIST_SAVE] Done: success={result.success}")
    await interaction.response.send_message(result.message)


async def playlist_load(cog: "Music", interaction: Interaction, name: str, replace: bool):
    print(f"[PLAYLIST_LOAD] Init: name={name}, replace={replace}")
    use_case = PlaylistLoadUseCase()
    result = use_case.execute(cog, name, replace)
    print(f"[PLAYLIST_LOAD] Done: success={result.success}")
    await interaction.response.send_message(result.message)
    if result.success:
        asyncio.create_task(cog.player.recommendation_service.ensure_recommendations(
            count=3,
            min_user_songs_required=3,
            remaining_songs_threshold=3,
            generation_cooldown_seconds=90,
        ))


async def playlist_delete(cog: "Music", interaction: Interaction, name: str):
    print(f"[PLAYLIST_DELETE] Init: name={name}")
    use_case = PlaylistDeleteUseCase()
    result = use_case.execute(cog, name)
    print(f"[PLAYLIST_DELETE] Done: success={result.success}")
    await interaction.response.send_message(result.message)


async def playlist_list(cog: "Music", interaction: Interaction):
    print(f"[PLAYLIST_LIST] Init")
    use_case = PlaylistListUseCase()
    has_playlists, result = use_case.execute(cog)
    if not has_playlists:
        print(f"[PLAYLIST_LIST] Done: empty")
        await interaction.response.send_message(result)
        return
    print(f"[PLAYLIST_LIST] Done: playlists listed")
    await interaction.response.send_message(result)


async def db_init(cog: "Music", interaction: Interaction):
    print(f"[DB_INIT] Init")
    try:
        use_case = DbInitUseCase()
        msg = use_case.execute(cog)
        print(f"[DB_INIT] Done")
        await interaction.response.send_message(msg)
    except Exception as e:
        print(f"[DB_INIT] Error: {e}")
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def set_volume(cog: "Music", interaction: Interaction, volume: int):
    """Handle /set_volume slash command. volume is 0-100 (percentage)."""
    print(f"[SET_VOLUME] Init: volume={volume}")
    await interaction.response.defer()

    from ..app.validators import validate_vc

    valid, vc, error = validate_vc(interaction)
    if not valid:
        await interaction.followup.send(error, ephemeral=True)
        return

    use_case = VolumeControlUseCase()
    # Convert percentage to 0.0-1.0 range
    volume_float = volume / 100.0
    result, result_message = use_case.execute(cog, vc, direction=0, value=volume_float)
    print(f"[SET_VOLUME] Done: result={result}")

    await interaction.followup.send(result_message, ephemeral=True)


async def cargar_favoritos(cog: "Music", interaction: Interaction, replace: bool = True):
    """Handle /cargar_favoritos slash command. Loads favourites into queue."""
    print(f"[CARGAR_FAVORITOS] Init: replace={replace}")
    from ..app.use_cases.load_favourites import LoadFavouritesUseCase

    use_case = LoadFavouritesUseCase()
    result = use_case.execute(cog, replace=replace)
    print(f"[CARGAR_FAVORITOS] Done: success={result.success}, count={result.songs_count}")

    if not result.success:
        await interaction.response.send_message(result.message, ephemeral=True)
        return

    await interaction.response.send_message(result.message)

    if replace and result.songs_count > 0:
        vc = interaction.guild.voice_client if interaction.guild else None
        if vc:
            await cog.player.play_current(vc, cog.player.build_player_embed, None)


async def ver_favoritos(cog: "Music", interaction: Interaction):
    """Handle /favoritos slash command. Show list of favourite songs."""
    print(f"[VER_FAVORITOS] Init")
    from ..app.use_cases.see_favourites import SeeFavouritesUseCase
    use_case = SeeFavouritesUseCase()
    has_songs, result = use_case.execute(cog)
    if not has_songs:
        print(f"[VER_FAVORITOS] Done: empty")
        await interaction.response.send_message(result)
        return
    print(f"[VER_FAVORITOS] Done: {result.count(chr(10)) + 1} songs")
    await interaction.response.send_message(result)


async def sacar_favorito(cog: "Music", interaction: Interaction):
    """Handle /sacar_favorito slash command. Remove a song from favourites via select."""
    print(f"[SACAR_FAVORITO] Init")
    try:
        await interaction.response.defer()
        from ..app.use_cases.prepare_remove_favourite import PrepareRemoveFavouriteUseCase
        from ..ui.favourite_selects import FavouriteRemoveSelect
        from ..ui.views import OptionsMusicView
        from features.music.messages import MSG_FAVOURITE_REMOVE_SELECT

        use_case = PrepareRemoveFavouriteUseCase()
        result = use_case.execute(cog)
        if not result.has_songs:
            await interaction.followup.send("No hay canciones en favoritos")
            return

        # Create a simple view with just the select
        view = discord.ui.View(timeout=45)
        view.add_item(FavouriteRemoveSelect(cog=cog, options_list=result.songs))
        print(f"[SACAR_FAVORITO] Done: {len(result.songs)} options")
        await interaction.followup.send(MSG_FAVOURITE_REMOVE_SELECT, view=view)
    except Exception as e:
        print(f"[SACAR_FAVORITO] Error: {e}")
        from shared.discord.responders import send_interaction_message
        from features.music.messages  import MSG_UNEXPECTED_ERROR
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)


async def rejected_songs(cog: "Music", interaction: Interaction):
    """Handle /rejected_songs slash command. Show list of rejected songs with unban select."""
    print(f"[REJECTED_SONGS] Init")
    try:
        await interaction.response.defer()
        from ..app.use_cases.prepare_unban_rejected import PrepareUnbanRejectedUseCase
        from ..ui.rejected_selects import RejectedRemoveSelect

        use_case = PrepareUnbanRejectedUseCase()
        result = use_case.execute(cog)
        if not result.has_songs:
            print(f"[REJECTED_SONGS] Done: empty")
            await interaction.followup.send(MSG_REJECTED_EMPTY)
            return

        # Build embed with rejected songs list
        embed = discord.Embed(title=MSG_REJECTED_LIST_TITLE, color=discord.Color.orange())
        for i, song in enumerate(result.songs[:25], start=1):
            embed.add_field(
                name=f"{i}. {song.get('artist', 'Unknown')} - {song.get('title', 'Unknown')}",
                value=f"Rechazada: {song.get('rejected_at', 'N/A')}",
                inline=False,
            )

        # Create view with select
        view = discord.ui.View(timeout=45)
        view.add_item(RejectedRemoveSelect(cog=cog, options_list=result.songs))
        print(f"[REJECTED_SONGS] Done: {len(result.songs)} options")
        await interaction.followup.send(embed=embed, view=view)
    except Exception as e:
        print(f"[REJECTED_SONGS] Error: {e}")
        from shared.discord.responders import send_interaction_message
        await send_interaction_message(interaction, MSG_UNEXPECTED_ERROR, ephemeral=True)
