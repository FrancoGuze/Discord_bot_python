from __future__ import annotations

import asyncio
import random
import uuid

import discord
import yt_dlp

from ..types import MusicData, PauseResumeResult, PlayerState, TransportResult


class MusicPlayerService:
    def __init__(self, bot, state: PlayerState):
        self.bot = bot
        self.state = state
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

    async def add_to_playlist(self, music_data: MusicData) -> bool:
        required = ["internal_id", "title", "uploader", "url"]
        if not music_data or not all(k in music_data for k in required):
            return False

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
        return True

    async def remove_from_playlist(self, song_id: uuid.UUID, vc: discord.VoiceClient | None):
        async with self.state.lock:
            current_song_id = None
            if self.state.queue and 0 <= self.state.current_index < len(self.state.queue):
                current_song_id = self.state.queue[self.state.current_index]["internal_id"]

            original_length = len(self.state.main_queue)
            self.state.main_queue = [song for song in self.state.main_queue if song["internal_id"] != song_id]

            if len(self.state.main_queue) == original_length:
                return False

            self.rebuild_queue(self.state.shuffle, reset_index=False)

            if current_song_id:
                for i, song in enumerate(self.state.queue):
                    if song["internal_id"] == current_song_id:
                        self.state.current_index = i
                        break
                else:
                    if vc:
                        vc.stop()

            if self.state.queue:
                self.state.current_index = min(self.state.current_index, len(self.state.queue) - 1)
            else:
                self.state.current_index = 0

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
        if not self.state.queue:
            return

        if self.state.current_index >= len(self.state.queue):
            if self.state.loop:
                self.state.current_index = 0
            else:
                return

        current_song = self.state.queue[self.state.current_index]
        if not current_song.get("url"):
            await self.play_next(vc)
            return

        if (
            self.state.next_song_in_queue
            and self.state.next_song_in_queue["internal_id"] == current_song["internal_id"]
            and self.state.next_song_in_queue.get("url")
        ):
            audio_url = self.state.next_song_in_queue.get("url")
            self.state.next_song_in_queue = None
        else:
            audio_url = await asyncio.to_thread(self.get_audio_url, current_song.get("url"))

        if not audio_url:
            await self.play_next(vc)
            return

        source = self.get_audio_track(audio_url)
        if not source:
            await self.play_next(vc)
            return

        asyncio.create_task(self.preload(self.state.current_index))

        def after(error):
            if error:
                return
            future = asyncio.run_coroutine_threadsafe(self._after_play(vc, build_embed, build_view), self.bot.loop)
            future.result()

        if vc.is_playing() or vc.is_paused():
            vc.stop()

        channel = self.state.player_channel or vc.channel.guild.system_channel
        if channel:
            embed = build_embed()
            view = build_view()
            await self._publish_player_message(channel=channel, embed=embed, view=view)

        vc.play(source, after=after)

    async def _after_play(self, vc: discord.VoiceClient, build_embed, build_view):
        if not vc or not vc.is_connected():
            return
        async with self.state.lock:
            if self.state.current_index >= len(self.state.queue):
                if self.state.loop and self.state.queue:
                    self.state.current_index = 0
                else:
                    return
            self.state.current_index += 1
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

    async def play_next(self, vc: discord.VoiceClient) -> TransportResult:
        if not vc:
            return TransportResult.UNAVAILABLE
        if vc.is_playing() or vc.is_paused():
            vc.stop()
            return TransportResult.ADVANCED
        return TransportResult.NO_ACTIVE_PLAYBACK

    async def play_prev(self, vc: discord.VoiceClient) -> TransportResult:
        if not vc:
            return TransportResult.UNAVAILABLE
        async with self.state.lock:
            self.state.current_index = max(self.state.current_index - 2, -1)
        if vc.is_playing() or vc.is_paused():
            vc.stop()
            return TransportResult.REWOUND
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

    def build_player_embed(self):
        if not self.state.queue:
            return discord.Embed(title="No hay canciones en la playlist", color=discord.Color.red())

        self.state.current_index = min(max(self.state.current_index, 0), len(self.state.queue) - 1)
        song = self.state.queue[self.state.current_index]
        embed = discord.Embed(
            title=song.get("title", "Unknown"),
            description=f"👤 {song.get('uploader', 'Unknown')}",
            color=discord.Color.green(),
        )
        thumbnail = f"https://img.youtube.com/vi/{song.get('id')}/hqdefault.jpg"
        embed.set_thumbnail(url=thumbnail)
        embed.set_footer(text=f"Canción {self.state.current_index + 1} de {len(self.state.queue)}")
        return embed
