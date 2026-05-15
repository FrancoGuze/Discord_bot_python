from __future__ import annotations

import asyncio
import random
import sys
import time
import uuid

import discord

from ..config import DEFAULT_VOLUME, SEEK_STEP_SECONDS, VOLUME_STEP
from ..domain.queue import QueueManager
from ..domain.state import MusicData, PlayerState
from ..domain.transport import PauseResumeResult, SeekResult, TransportResult, VolumeResult
from ..services.lastfm_service import LastFmService
from ..services.recommendation_service import RecommendationService
from ..services.youtube_service import YoutubeService
from ..ui.message_publisher import PlayerMessagePublisher
from ..ui.playback_ui import PlaybackUIFactory
from ..ui.playback_views import PlaybackViewFactory
from ..ui.presenters import PlayerPresenter


class MusicPlayerService:
    def __init__(self, bot, state: PlayerState, cog=None, lastfm_service: LastFmService | None = None, vibe_repo=None):
        self.bot = bot
        self.state = state
        self.cog = cog  # Referencia al cog para UI
        self.youtube_service = YoutubeService()
        self.queue_manager = QueueManager(state)
        self.message_publisher = PlayerMessagePublisher()
        self.presenter = PlayerPresenter()
        self.playback_ui = PlaybackUIFactory(cog) if cog else None
        self.view_factory = PlaybackViewFactory()
        # Servicio de recomendaciones IA con cascada Last.fm
        self.recommendation_service = RecommendationService(self, lastfm_service=lastfm_service, vibe_repo=vibe_repo)

    async def search_youtube(self, query: str) -> list[MusicData]:
        return await self.youtube_service.search_youtube(query)

    async def add_to_playlist(self, music_data: MusicData, source: str = "user") -> bool:
        required = ["internal_id", "title", "uploader", "url"]
        if not music_data or not all(k in music_data for k in required):
            return False

        # Agregar el campo source (user o ai)
        music_data["source"] = source

        async with self.state.lock:
            self.state.main_queue.append(music_data)
            if self.state.shuffle:
                if len(self.state.queue) <= 0:
                    self.state.queue.append(music_data)
                else:
                    pos = random.randint(self.state.current_index + 1, len(self.state.queue))
                    self.state.queue.insert(pos, music_data)
            else:
                self.state.queue.append(music_data)

        # Trigger: delegar recomendaciones IA al servicio (él valida internamente)
        asyncio.create_task(self.recommendation_service.ensure_recommendations(
            count=3,
            min_user_songs_required=3,
            remaining_songs_threshold=3,
            generation_cooldown_seconds=90,
        ))

        return True

    async def remove_from_playlist(self, song_id: uuid.UUID, vc: discord.VoiceClient | None):
        async with self.state.lock:
            # ETAPA 7: Usar current_song
            current_song_id = None
            if self.state.current_song:
                current_song_id = self.state.current_song.get("internal_id")

            original_length = len(self.state.main_queue)
            self.state.main_queue = [song for song in self.state.main_queue if song["internal_id"] != song_id]

            if len(self.state.main_queue) == original_length:
                return False

            self.rebuild_queue(self.state.shuffle, reset_index=False)

            # ETAPA 7: Actualizar current_song si se eliminó la canción actual
            if current_song_id and self.state.queue:
                # Buscar la canción en la nueva queue
                found = False
                for i, song in enumerate(self.state.queue):
                    if song["internal_id"] == current_song_id:
                        self.state.current_index = i
                        self.state.current_song = song
                        found = True
                        break
                if not found:
                    # La canción actual fue eliminada, usar el índice ajustado
                    if self.state.queue:
                        self.state.current_index = min(self.state.current_index, len(self.state.queue) - 1)
                        self.state.current_song = self.state.queue[self.state.current_index]
                    else:
                        self.state.current_index = 0
                        self.state.current_song = None
            elif self.state.queue:
                self.state.current_index = min(self.state.current_index, len(self.state.queue) - 1)
                self.state.current_song = self.state.queue[self.state.current_index]
            else:
                self.state.current_index = 0
                self.state.current_song = None

        # Trigger: delegar recomendaciones IA al servicio (él valida internamente)
        asyncio.create_task(self.recommendation_service.ensure_recommendations(
            count=3,
            min_user_songs_required=3,
            remaining_songs_threshold=3,
            generation_cooldown_seconds=90,
        ))

        return True

    def get_audio_url(self, audio_url: str) -> tuple[str | None, float | None]:
        """Extract stream URL and duration. Returns (url, duration) tuple."""
        return self.youtube_service.get_audio_url(audio_url)

    def get_audio_track(self, audio_url: str, seek_offset: float = 0.0):
        """Create an audio source from URL. Uses FFmpegPCMAudio because
        PCMVolumeTransformer requires raw PCM frames, not Opus-encoded data.
        Discord.py re-encodes PCM to Opus internally after volume adjustment."""
        if not audio_url.strip():
            return None

        before_options = "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5"
        if seek_offset > 0:
            before_options = f"-ss {seek_offset} " + before_options

        return discord.FFmpegPCMAudio(
            audio_url,
            before_options=before_options,
            options="-vn -bufsize 64k",
            stderr=sys.stderr
        )

    async def preload(self, current_index: int):
        if current_index + 1 < len(self.state.queue):
            preload_song = self.state.queue[current_index + 1]
            preload_url, _ = await asyncio.to_thread(self.get_audio_url, preload_song.get("url"))
            self.state.next_song_in_queue = {"internal_id": preload_song.get("internal_id"), "url": preload_url}
        elif self.state.loop and current_index + 1 >= len(self.state.queue):
            preload_song = self.state.queue[0]
            preload_url, _ = await asyncio.to_thread(self.get_audio_url, preload_song.get("url"))
            self.state.next_song_in_queue = {"internal_id": preload_song.get("internal_id"), "url": preload_url}

    async def play_current(self, vc: discord.VoiceClient, build_embed, build_view, is_seeking: bool = False):
        print(f"[play_current] Init")
        print(f"[play_current] Params: current_index={self.state.current_index}, current_song={self.state.current_song.get('title') if self.state.current_song else None}, queue_len={len(self.state.queue)}, is_seeking={is_seeking}")
        
        # --- 1. Validar queue no vacía ---
        if not self.state.queue:
            print("[play_current] ❌ Queue vacía, return early")
            return
        print(f"[play_current] ✓ Queue tiene {len(self.state.queue)} canciones")

        # --- 2. Check si current_index está en rango ---
        if self.state.current_index >= len(self.state.queue):
            print(f"[play_current] ⚠️ current_index={self.state.current_index} >= queue_len, checking loop")
            if self.state.loop:
                self.state.current_index = 0
                print(f"[play_current] 🔄 Loop enabled, reseteando current_index a 0")
            else:
                print("[play_current] ❌ Fin de cola (sin loop), return early")
                return

        # --- 3. Inicializar current_song si es None ---
        if self.state.current_song is None:
            print("[play_current] ⚠️ current_song es None, inicializando...")
            self.state.current_song = self.state.queue[self.state.current_index]
            print(f"[play_current] ✓ Initialized current_song to: {self.state.current_song.get('title')}")
        else:
            print(f"[play_current] ✓ current_song ya existe: {self.state.current_song.get('title')}")

        # --- 4. Usar current_song ---
        current_song = self.state.current_song
        print(f"[play_current] 📌 Using song: {current_song.get('title')}")

        # --- 5. Check si tiene URL ---
        if not current_song.get("url"):
            print("[play_current] ⚠️ No URL en song, calling play_next")
            await self.play_next(vc)
            return
        print(f"[play_current] ✓ Song tiene URL: {current_song.get('url')}")

        # --- 6. Obtener audio_url (cache o fresh) ---
        if (
            not is_seeking
            and self.state.next_song_in_queue
            and self.state.next_song_in_queue["internal_id"] == current_song["internal_id"]
            and self.state.next_song_in_queue.get("url")
        ):
            audio_url = self.state.next_song_in_queue.get("url")
            print(f"[play_current] ✓ Usando cached URL from next_song_in_queue")
            self.state.next_song_in_queue = None
        else:
            print("[play_current] 🔄 Obteniendo fresh audio_url via yt_dlp...")
            audio_url, duration = await asyncio.to_thread(self.get_audio_url, current_song.get("url"))
            if audio_url:
                print(f"[play_current] ✓ Fresh URL obtained: {audio_url[:50]}...")
                # Cache duration from full metadata extraction
                if duration is not None and current_song.get("duration") is None:
                    current_song["duration"] = duration
                    print(f"[play_current] ✓ Cached duration: {duration}s")
            else:
                print("[play_current] ❌ No se pudo obtener audio_url, calling play_next")
                await self.play_next(vc)
                return

        # --- 7. Crear audio source ---
        print("[play_current] 🔄 Creando audio source...")
        seek_offset = self.state.seek_offset if is_seeking else 0.0
        source = self.get_audio_track(audio_url, seek_offset=seek_offset)
        if not source:
            print("[play_current] ❌ get_audio_track returned None, calling play_next")
            await self.play_next(vc)
            return
        print(f"[play_current] ✓ Source created: {source}")

        # --- 8. Wrap source in PCMVolumeTransformer ---
        source = discord.PCMVolumeTransformer(source, volume=self.state.volume)
        print(f"[play_current] ✓ Wrapped in PCMVolumeTransformer, volume={self.state.volume}")

        # --- 9. Preload siguiente ---
        print(f"[play_current] 🔄 Preloading next song (index {self.state.current_index + 1})")
        asyncio.create_task(self.preload(self.state.current_index))

        # --- 10. Setup callback after ---
        def after(error):
            print(f"[play_current/after] Callback triggered, error={error}")
            if error:
                print(f"[play_current/after] ❌ Error in playback: {error}")
                return
            print(f"[play_current/after] ✅ Calling _after_play")
            future = asyncio.run_coroutine_threadsafe(self._after_play(vc, build_embed, build_view), self.bot.loop)
            future.result()

        # --- 11. Guard: no interrumpir reproducción activa ---
        # IMPORTANTE: cortar acá evita el loop de
        # stop() -> after() -> _after_play() -> play_current()
        # que estaba saltando canciones rápidamente.
        if vc.is_playing() or vc.is_paused():
            print("[play_current] ⚠️ VC already playing/paused, skipping play_current to avoid forced stop")
            return

        # --- 12. Track playback position ---
        if is_seeking:
            # Keep seek_offset as-is, adjust start time to reflect the offset
            self.state.playback_start_time = time.monotonic()
        else:
            # New song or normal play: reset seek state
            self.state.seek_offset = 0.0
            self.state.playback_start_time = time.monotonic()

        # --- 13. Publicar embed ---
        channel = self.state.player_channel or vc.channel.guild.system_channel
        if channel:
            print(f"[play_current] 📢 Publishing embed to channel: {channel}")
            embed = self.build_player_embed() if build_embed is None else build_embed()
            if build_view is None and self.playback_ui is not None:
                view = self.playback_ui.build_player_view()
            else:
                view = build_view()
            await self._publish_player_message(channel=channel, embed=embed, view=view)
        else:
            print("[play_current] ⚠️ No player_channel, skipping publish")

        # --- 14. Play ---
        print(f"[play_current] 🎵 Calling vc.play(), source={source}")
        vc.play(source, after=after)
        print("[play_current] ✅ vc.play() called successfully")

    async def _after_play(self, vc: discord.VoiceClient, build_embed, build_view):
        print(f"[_after_play] Init")
        print(f"[_after_play] Params: is_skipping={self.state.is_skipping}, current_index={self.state.current_index}")
        
        if not vc or not vc.is_connected():
            print("[_after_play] VC no conectado, return")
            return

        # ETAPA 4: Verificar si estamos en modo skip manual
        if self.state.is_skipping:
            print("[_after_play] is_skipping=True, clearing and returning")
            self.state.is_skipping = False
            return

        # Trigger: delegar recomendaciones IA ANTES de avanzar el índice.
        # Esto garantiza que incluso si la queue está por vaciarse,
        # se dispare la generación de canciones nuevas.
        asyncio.create_task(self.recommendation_service.ensure_recommendations(
            count=3,
            min_user_songs_required=3,
            remaining_songs_threshold=2,
            generation_cooldown_seconds=90,
        ))

        # Avanzar usando move_index
        print("[_after_play] Calling move_index(+1)")
        next_song = self.move_index(+1)
        if next_song is None:
            # No hay siguiente canción (fin de cola sin loop)
            print("[_after_play] ❌ No next song (end of queue, no loop), stopping playback")
            self.state.current_song = None
            self.state.playback_start_time = None
            self.state.seek_offset = 0.0
            
            # Publicar embed de fin de playlist
            end_embed = self.build_end_embed()
            end_view = self.view_factory.build_end_queue_view(self.cog, vc, build_embed, build_view)
            await self._publish_player_message(
                channel=self.state.player_channel,
                embed=end_embed,
                view=end_view
            )
            return

        print("[_after_play] Calling play_current")
        await self.play_current(vc, build_embed, build_view)

    async def _publish_player_message(self, channel, embed: discord.Embed, view: discord.ui.View):
        await self.message_publisher.publish_player_message(
            state=self.state,
            channel=channel,
            embed=embed,
            view=view,
        )

    async def play_next(self, vc: discord.VoiceClient, build_embed=None, build_view=None) -> TransportResult:
        print(f"[play_next] Init")
        print(f"[play_next] Params: vc={vc}, is_playing={vc.is_playing() if vc else None}, is_paused={vc.is_paused() if vc else None}")
        
        if not vc:
            return TransportResult.UNAVAILABLE
        if vc.is_playing() or vc.is_paused():
            # ETAPA 5: Usar move_index + is_skipping
            print("[play_next] Setting is_skipping=True and calling move_index(+1)")
            self.state.is_skipping = True
            self.move_index(+1)
            vc.stop()
            # OPCIÓN 1: Llamar a play_current para reproducir la nueva canción
            if self.state.current_song:
                print("[play_next] Calling play_current for new song")
                # Usar self.cog directamente
                if build_embed is None:
                    build_embed = self.build_player_embed
                if build_view is None:
                    build_view = self.playback_ui.build_player_view if self.playback_ui is not None else None
                await self.play_current(vc, build_embed, build_view)
            return TransportResult.ADVANCED
        print("[play_next] No active playback, return NO_ACTIVE_PLAYBACK")
        return TransportResult.NO_ACTIVE_PLAYBACK

    async def play_prev(self, vc: discord.VoiceClient, build_embed=None, build_view=None) -> TransportResult:
        print(f"[play_prev] Init")
        print(f"[play_prev] Params: vc={vc}, is_playing={vc.is_playing() if vc else None}, is_paused={vc.is_paused() if vc else None}")
        
        if not vc:
            return TransportResult.UNAVAILABLE
        if vc.is_playing() or vc.is_paused():
            # ETAPA 5: Usar move_index + is_skipping (en lugar de hack -2)
            print("[play_prev] Setting is_skipping=True and calling move_index(-1)")
            self.state.is_skipping = True
            self.move_index(-1)
            vc.stop()
            # OPCIÓN 1: Llamar a play_current para reproducir la nueva canción
            if self.state.current_song:
                print("[play_prev] Calling play_current for new song")
                # Usar self.cog directamente
                if build_embed is None:
                    build_embed = self.build_player_embed
                if build_view is None:
                    build_view = self.playback_ui.build_player_view if self.playback_ui is not None else None
                await self.play_current(vc, build_embed, build_view)
            return TransportResult.REWOUND
        print("[play_prev] No active playback, return NO_ACTIVE_PLAYBACK")
        return TransportResult.NO_ACTIVE_PLAYBACK

    def pause_resume_song(self, vc: discord.VoiceClient) -> PauseResumeResult:
        if not vc:
            return PauseResumeResult.UNAVAILABLE
        if vc.is_playing():
            vc.pause()
            return PauseResumeResult.PAUSED
        if vc.is_paused():
            vc.resume()
            return PauseResumeResult.RESUMED
        return PauseResumeResult.IDLE

    def rebuild_queue(self, do_shuffle: bool, reset_index: bool = False):
        self.queue_manager.rebuild_queue(do_shuffle=do_shuffle, reset_index=reset_index)

    def move_index(self, direction: int = 0) -> MusicData | None:
        print(f"[move_index] Init")
        print(f"[move_index] Params: direction={direction}, current_index={self.state.current_index}, loop={self.state.loop}, shuffle={self.state.shuffle}, queue_len={len(self.state.queue)}")
        result = self.queue_manager.move_index(direction=direction)
        if result is None:
            print("[move_index] End of queue or empty queue, return None")
            return None
        print(f"[move_index] Done: new_index={self.state.current_index}, song={self.state.current_song.get('title')}")
        return result

    def build_player_embed(self):
        return self.presenter.build_player_embed(self.state)

    def build_end_embed(self) -> discord.Embed:
        return self.presenter.build_end_embed()

    # ── Track Controls ────────────────────────────────────────────

    def set_volume(self, vc: discord.VoiceClient, direction: int = 0, value: float | None = None) -> VolumeResult:
        """Adjust or set volume.

        Args:
            vc: The voice client.
            direction: +1 to increase, -1 to decrease, 0 for absolute set.
            value: Absolute volume 0.0–1.0 (used when direction=0 with value set).

        Returns:
            VolumeResult indicating what happened.
        """
        if not vc:
            return VolumeResult.UNAVAILABLE

        if value is not None:
            # Absolute set via slash command (value comes as 0-100, already converted to 0-1)
            new_volume = max(0.0, min(1.0, value))
            self.state.volume = new_volume
        elif direction > 0:
            new_volume = min(1.0, self.state.volume + VOLUME_STEP)
            if new_volume == self.state.volume and self.state.volume >= 1.0:
                return VolumeResult.ALREADY_MAX
            self.state.volume = new_volume
        elif direction < 0:
            new_volume = max(0.0, self.state.volume - VOLUME_STEP)
            if new_volume == self.state.volume and self.state.volume <= 0.0:
                return VolumeResult.ALREADY_MIN
            self.state.volume = new_volume
        else:
            # direction=0 with no value — shouldn't happen, but return current
            return VolumeResult.IDLE

        # Apply to current source if playing
        if vc.source and isinstance(vc.source, discord.PCMVolumeTransformer):
            vc.source.volume = self.state.volume

        if value is not None:
            return VolumeResult.SET
        return VolumeResult.INCREASED if direction > 0 else VolumeResult.DECREASED

    def get_current_position(self) -> float | None:
        """Return current playback position in seconds, or None if not playing."""
        if self.state.playback_start_time is None:
            return None
        elapsed = time.monotonic() - self.state.playback_start_time
        position = elapsed + self.state.seek_offset
        return max(0.0, position)

    async def seek_track(self, vc: discord.VoiceClient, direction: int = 0, position: float | None = None, build_embed=None, build_view=None) -> SeekResult:
        """Seek within the current track.

        Args:
            vc: The voice client.
            direction: +1 for forward, -1 for backward, 0 for absolute position.
            position: Absolute position in seconds (used with direction=0).
            build_embed: Embed builder for re-publishing.
            build_view: View builder for re-publishing.

        Returns:
            SeekResult indicating what happened.
        """
        if not vc:
            return SeekResult.UNAVAILABLE
        if not vc.is_playing() and not vc.is_paused():
            return SeekResult.NO_ACTIVE_PLAYBACK

        current_song = self.state.current_song
        if not current_song or not current_song.get("url"):
            return SeekResult.NO_ACTIVE_PLAYBACK

        # Check duration availability
        duration = current_song.get("duration")
        if duration is None:
            return SeekResult.NO_DURATION

        # Calculate current position
        current_pos = self.get_current_position()
        if current_pos is None:
            current_pos = 0.0

        # Calculate new position
        if position is not None:
            new_pos = position
        elif direction > 0:
            new_pos = current_pos + SEEK_STEP_SECONDS
        elif direction < 0:
            new_pos = current_pos - SEEK_STEP_SECONDS
        else:
            return SeekResult.NO_ACTIVE_PLAYBACK

        # Clamp: floor at 0
        if new_pos < 0:
            new_pos = 0.0

        # Ceiling: if seeking past duration, skip to next song
        if new_pos >= duration:
            print(f"[seek_track] Position {new_pos}s >= duration {duration}s, advancing to next song")
            self.state.is_skipping = True
            self.move_index(+1)
            vc.stop()
            if self.state.current_song:
                if build_embed is None:
                    build_embed = self.build_player_embed
                if build_view is None:
                    build_view = self.playback_ui.build_player_view if self.playback_ui is not None else None
                await self.play_current(vc, build_embed, build_view)
            return SeekResult.END_OF_TRACK

        # Update seek state
        self.state.seek_offset = new_pos
        self.state.is_skipping = True
        print(f"[seek_track] Seeking to {new_pos}s (was {current_pos}s)")

        # Stop current playback
        vc.stop()

        # Play from new position
        if build_embed is None:
            build_embed = self.build_player_embed
        if build_view is None:
            build_view = self.playback_ui.build_player_view if self.playback_ui is not None else None

        self.state.is_skipping = False
        await self.play_current(vc, build_embed, build_view, is_seeking=True)

        if new_pos == 0.0:
            return SeekResult.SEEKED_TO_START
        return SeekResult.SEEKED
