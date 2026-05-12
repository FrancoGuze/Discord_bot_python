from __future__ import annotations

import asyncio
import random
import sys
import uuid

import discord
import yt_dlp

from ..types import MusicData, PauseResumeResult, PlayerState, TransportResult
from ..services.recommendation_service import RecommendationService


class MusicPlayerService:
    def __init__(self, bot, state: PlayerState, cog=None):
        self.bot = bot
        self.state = state
        self.cog = cog  # Referencia al cog para UI
        self.yt_multi_opts = {
            "quiet": True,
            "noplaylist": True,
            "extract_flat": True,
        }
        self.yt_single_opts = {
            "format": "bestaudio[ext=webm]/bestaudio/best",
            "quiet": True,
            "noplaylist": True,
            "retries": 3,
            "fragment_retries": 3,
            "http_headers": {"User-Agent": "Mozilla/5.0"},
            "js_runtimes": {"node": {"path": "/usr/bin/node"}},
            "cookiesfrombrowser": ("brave",),
        }
        # Servicio de recomendaciones IA
        self.recommendation_service = RecommendationService(self)

    async def search_youtube(self, query: str) -> list[MusicData]:
        def _search(search: str):
            with yt_dlp.YoutubeDL(self.yt_multi_opts) as ylp:
                return ylp.extract_info(f"ytsearch4:{search}", download=False)

        search_res = await asyncio.to_thread(_search, query)
        search_entries = [e for e in search_res.get("entries", []) if e]
        search_list: list[MusicData] = [
            {
                "internal_id": uuid.uuid4(),
                "title": video["title"][:99],
                "url": f"https://www.youtube.com/watch?v={video['id']}",
                "uploader": video["uploader"],
                "view_count": video["view_count"],
                "id": video["id"],
            }
            for video in search_entries
        ]
        search_list.sort(key=lambda x: x["view_count"] or 0, reverse=True)
        return search_list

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

        # Trigger: verificar si se necesitan recomendaciones IA
        remaining = len(self.state.queue) - 1 - self.state.current_index
        if self.state.generate_ai_recommendations and remaining <= 3:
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

        # Trigger: verificar si se necesitan recomendaciones IA
        remaining = len(self.state.queue) - 1 - self.state.current_index
        if self.state.generate_ai_recommendations and remaining <= 3:
            asyncio.create_task(self.recommendation_service.ensure_recommendations(
                count=3,
                min_user_songs_required=3,
                remaining_songs_threshold=3,
                generation_cooldown_seconds=90,
            ))

        return True

    def get_audio_url(self, audio_url: str) -> str | None:
        try:
            with yt_dlp.YoutubeDL(self.yt_single_opts) as ylp:
                stream = ylp.extract_info(audio_url, download=False)
                return stream.get("url")
        except Exception:
            return None

    def get_audio_track(self, audio_url: str):
        if not audio_url.strip():
            return None
            
        return discord.FFmpegOpusAudio(
            audio_url,
            before_options="-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
            options="-vn -bufsize 64k",
            stderr=sys.stderr
        )

    async def preload(self, current_index: int):
        if current_index + 1 < len(self.state.queue):
            preload_song = self.state.queue[current_index + 1]
            preload_url = await asyncio.to_thread(self.get_audio_url, preload_song.get("url"))
            self.state.next_song_in_queue = {"internal_id": preload_song.get("internal_id"), "url": preload_url}
        elif self.state.loop and current_index + 1 >= len(self.state.queue):
            preload_song = self.state.queue[0]
            preload_url = await asyncio.to_thread(self.get_audio_url, preload_song.get("url"))
            self.state.next_song_in_queue = {"internal_id": preload_song.get("internal_id"), "url": preload_url}

    async def play_current(self, vc: discord.VoiceClient, build_embed, build_view):
        print(f"[play_current] Init")
        print(f"[play_current] Params: current_index={self.state.current_index}, current_song={self.state.current_song.get('title') if self.state.current_song else None}, queue_len={len(self.state.queue)}")
        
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
            self.state.next_song_in_queue
            and self.state.next_song_in_queue["internal_id"] == current_song["internal_id"]
            and self.state.next_song_in_queue.get("url")
        ):
            audio_url = self.state.next_song_in_queue.get("url")
            print(f"[play_current] ✓ Usando cached URL from next_song_in_queue")
            self.state.next_song_in_queue = None
        else:
            print("[play_current] 🔄 Obteniendo fresh audio_url via yt_dlp...")
            audio_url = await asyncio.to_thread(self.get_audio_url, current_song.get("url"))
            if audio_url:
                print(f"[play_current] ✓ Fresh URL obtained: {audio_url[:50]}...")
            else:
                print("[play_current] ❌ No se pudo obtener audio_url, calling play_next")
                await self.play_next(vc)
                return

        # --- 7. Crear audio source ---
        print("[play_current] 🔄 Creando audio source...")
        source = self.get_audio_track(audio_url)
        if not source:
            print("[play_current] ❌ get_audio_track returned None, calling play_next")
            await self.play_next(vc)
            return
        print(f"[play_current] ✓ Source created: {source}")

        # --- 8. Preload siguiente ---
        print(f"[play_current] 🔄 Preloading next song (index {self.state.current_index + 1})")
        asyncio.create_task(self.preload(self.state.current_index))

        # --- 9. Setup callback after ---
        def after(error):
            print(f"[play_current/after] Callback triggered, error={error}")
            if error:
                print(f"[play_current/after] ❌ Error in playback: {error}")
                return
            print(f"[play_current/after] ✅ Calling _after_play")
            future = asyncio.run_coroutine_threadsafe(self._after_play(vc, build_embed, build_view), self.bot.loop)
            future.result()

        # --- 10. Guard: no interrumpir reproducción activa ---
        # IMPORTANTE: cortar acá evita el loop de
        # stop() -> after() -> _after_play() -> play_current()
        # que estaba saltando canciones rápidamente.
        if vc.is_playing() or vc.is_paused():
            print("[play_current] ⚠️ VC already playing/paused, skipping play_current to avoid forced stop")
            return

        # --- 11. Publicar embed ---
        channel = self.state.player_channel or vc.channel.guild.system_channel
        if channel:
            print(f"[play_current] 📢 Publishing embed to channel: {channel}")
            embed = build_embed()
            view = build_view()
            await self._publish_player_message(channel=channel, embed=embed, view=view)
        else:
            print("[play_current] ⚠️ No player_channel, skipping publish")

        # --- 12. Play ---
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

        # Avanzar usando move_index
        print("[_after_play] Calling move_index(+1)")
        next_song = self.move_index(+1)
        if next_song is None:
            # No hay siguiente canción (fin de cola sin loop)
            print("[_after_play] ❌ No next song (end of queue, no loop), stopping playback")
            self.state.current_song = None
            
            # Publicar embed de fin de playlist
            from features.music.ui.views import EndQueueView
            end_embed = self.build_end_embed()
            end_view = EndQueueView(self.cog, vc, build_embed, build_view)
            await self._publish_player_message(
                channel=self.state.player_channel,
                embed=end_embed,
                view=end_view
            )
            return

        # Trigger: verificar si se necesitan recomendaciones IA
        if self.state.generate_ai_recommendations:
            remaining = len(self.state.queue) - 1 - self.state.current_index
            print(f"[_after_play] AI trigger check: remaining={remaining}, flag={self.state.generate_ai_recommendations}")
            if remaining <= 3:
                asyncio.create_task(self.recommendation_service.ensure_recommendations(
                    count=3,
                    min_user_songs_required=3,
                    remaining_songs_threshold=2,
                    generation_cooldown_seconds=90,
                ))

        print("[_after_play] Calling play_current")
        await self.play_current(vc, build_embed, build_view)

    async def _publish_player_message(self, channel, embed: discord.Embed, view: discord.ui.View):
        previous_message = self.state.player_message
        self.state.player_message = await channel.send(embed=embed, view=view)

        if not previous_message:
            return

        try:
            await previous_message.delete()
        except (discord.NotFound, discord.Forbidden, discord.HTTPException):
            pass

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
                    from features.music.ui.views import PlayerView
                    build_view = lambda: PlayerView(self.cog)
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
                    from features.music.ui.views import PlayerView
                    build_view = lambda: PlayerView(self.cog)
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
        if not self.state.main_queue:
            return
        if do_shuffle:
            self.state.queue = random.sample(self.state.main_queue, len(self.state.main_queue))
        else:
            self.state.queue = self.state.main_queue.copy()
        if reset_index:
            self.state.current_index = 0

    def move_index(self, direction: int = 0) -> MusicData | None:
        """
        Función centralizada para mover el índice de reproducción.
        
        direction: 0 = mantener índice actual, +1 = siguiente, -1 = anterior
        
        Retorna: MusicData de la nueva canción actual o None si no hay canción.
        """
        print(f"[move_index] Init")
        print(f"[move_index] Params: direction={direction}, current_index={self.state.current_index}, loop={self.state.loop}, shuffle={self.state.shuffle}, queue_len={len(self.state.queue)}")
        
        # 1. Validar queue no vacía
        if not self.state.queue:
            print("[move_index] Queue vacía, return None")
            return None
        
        # 2. Calcular nuevo índice
        new_index = self.state.current_index + direction
        
        # 3. ETAPA 8: Controlar límites CON loop
        if new_index < 0:
            new_index = 0
        if new_index >= len(self.state.queue):
            if self.state.loop:
                new_index = 0  # Reiniciar al inicio
                print(f"[move_index] Loop enabled, resetting to index 0")
            else:
                print("[move_index] End of queue (no loop), return None")
                return None  # Fin de cola
        
        # 4. Actualizar índice
        self.state.current_index = new_index
        
        # 5. Actualizar current_song
        self.state.current_song = self.state.queue[new_index]
        
        # 6. Retornar canción
        print(f"[move_index] Done: new_index={new_index}, song={self.state.current_song.get('title')}")
        return self.state.current_song

    def build_player_embed(self):
        if not self.state.queue:
            return discord.Embed(title="No hay canciones en la playlist", color=discord.Color.red())

        # ETAPA 7: Usar current_song directamente
        song = self.state.current_song
        if not song:
            return discord.Embed(title="No hay canción reproduciéndose", color=discord.Color.red())

        embed = discord.Embed(
            title=song.get("title", "Unknown"),
            description=f"👤 {song.get('uploader', 'Unknown')}",
            color=discord.Color.green(),
        )

        # Si es recomendación de IA, agregar un field
        if song.get("source") == "ai":
            embed.add_field(name="💡 Recomendación IA", value="Esta canción fue sugerida por inteligencia artificial", inline=False)

        thumbnail = f"https://img.youtube.com/vi/{song.get('id')}/hqdefault.jpg"
        embed.set_thumbnail(url=thumbnail)
        embed.set_footer(text=f"Canción {self.state.current_index + 1} de {len(self.state.queue)}")
        return embed

    def build_end_embed(self) -> discord.Embed:
        """Embed mostrado cuando termina la cola de reproducción."""
        return discord.Embed(
            title="🏁 No hay más canciones",
            description="La playlist ha terminado. ¿Qué quieres hacer?",
            color=discord.Color.yellow()
        )
