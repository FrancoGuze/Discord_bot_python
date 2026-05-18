"""Recommendation engine with Last.fm cascade and AI tag extraction.

Flow:
  1. ensure_recommendations() validates triggers (flag, cooldown, threshold, lock)
  2. _generate_and_add_recommendations() executes the three-level cascade:
     - Level 1: track.getSimilar per seed song
     - Level 2: artist.getSimilar + artist.getTopTracks per seed artist
     - Level 3: AI extracts genre/mood tags → tag.getTopTracks per tag
  3. Candidates are deduplicated against the current queue
  4. Each surviving candidate is resolved via YouTube for Discord playback
  5. MusicData entries are added to the queue with source="ai"
"""

from __future__ import annotations

import asyncio
import re
import time
import uuid
from typing import TYPE_CHECKING

import yt_dlp
from huggingface_hub import InferenceClient

from ..config import (
    HF_API_KEY,
    HF_MAX_RETRIES,
    HF_MAX_TOKENS,
    HF_MODEL,
    HF_TIMEOUT_SECONDS,
    REC_CASCADE_MIN_RESULTS,
    REC_COOLDOWN_SECONDS,
    REC_DEFAULT_COUNT,
    REC_LEVEL_1_ENABLED,
    REC_LEVEL_2_ENABLED,
    REC_LEVEL_2B_ENABLED,
    REC_LEVEL_3_ENABLED,
    REC_MIN_USER_SONGS,
    REC_REMAINING_THRESHOLD,
    REC_TOP_TAGS_LIMIT,
)
from ..domain.lastfm import AITagExtraction, LastFmTrack
from ..domain.state import MusicData
from ..infrastructure.utils import normalize_title
from .lastfm_service import LastFmService

if TYPE_CHECKING:
    from ..core.player import MusicPlayerService


class RecommendationService:
    """
    Servicio de recomendaciones con cascada Last.fm → AI tags → YouTube.

    Tres niveles de fallback:
    - Nivel 1: track.getSimilar para cada seed song
    - Nivel 2: artist.getSimilar + artist.getTopTracks para artistas seed
    - Nivel 3: AI extrae tags de género → tag.getTopTracks
    """

    def __init__(
        self,
        player_service: MusicPlayerService,
        lastfm_service: LastFmService | None = None,
        vibe_repo=None,
        rejected_repo=None,
    ):
        self.player_service = player_service
        self.lastfm = lastfm_service or LastFmService()
        self.vibe_repo = vibe_repo
        self.rejected_repo = rejected_repo

        # Configuración desde config.py
        self._min_user_songs_required: int = REC_MIN_USER_SONGS
        self._remaining_songs_threshold: int = REC_REMAINING_THRESHOLD
        self._generation_cooldown_seconds: int = REC_COOLDOWN_SECONDS
        self._default_count: int = REC_DEFAULT_COUNT
        self._cascade_min_results: int = REC_CASCADE_MIN_RESULTS
        self._top_tags_limit: int = REC_TOP_TAGS_LIMIT

        # Enable/disable cascade levels (useful for testing individual levels)
        self._level_1_enabled: bool = REC_LEVEL_1_ENABLED
        self._level_2_enabled: bool = REC_LEVEL_2_ENABLED
        self._level_2b_enabled: bool = REC_LEVEL_2B_ENABLED
        self._level_3_enabled: bool = REC_LEVEL_3_ENABLED
        self._hf_timeout_seconds: int = HF_TIMEOUT_SECONDS
        self._hf_max_retries: int = HF_MAX_RETRIES

        # Estado runtime para evitar múltiples requests simultáneas
        self._is_generating: bool = False
        self._last_generation_at: float | None = None

        # Cliente de HuggingFace (solo para Level 3: extracción de tags)
        self._hf_client = InferenceClient(api_key=HF_API_KEY)

        # Batch-loaded rejected keys during generation (cleared in finally)
        self._rejected_keys: dict | None = None

    # ── Vibe tag extraction (Level 2b, no AI) ────────────────────────

    @staticmethod
    def _extract_tags_from_vibe(vibe: str) -> list[str]:
        """
        Extract simple tags from a vibe string for Level 2b.

        Splits by commas and common delimiters, normalizes to lowercase,
        and removes tags that are too long or look like sentences.

        Example: "Rock nacional, alternativo, melancólico" → ["rock nacional", "alternativo", "melancólico"]
        """
        if not vibe:
            return []

        # Split by comma, semicolon, or "y"/"and"
        parts = re.split(r'[,;]|(?:\s+y\s+)|(?:\s+and\s+)', vibe)

        tags: list[str] = []
        for part in parts:
            tag = part.strip().lower()
            # Remove articles at the start
            tag = re.sub(r'^(el|la|los|las|the|a|an|un|una|unos|unas)\s+', '', tag)
            tag = tag.strip()
            # Skip empty, too long, or sentence-like tags
            if not tag or len(tag) > 40:
                continue
            # Skip if it looks like a sentence (contains verb-like patterns)
            if any(word in tag for word in ["me gusta", "i like", "i love", "estilo", "style"]):
                continue
            tags.append(tag)

        # Deduplicate preserving order
        seen: set[str] = set()
        unique: list[str] = []
        for tag in tags:
            if tag not in seen:
                seen.add(tag)
                unique.append(tag)

        return unique

    def _resolve_vibe(
        self, user_id: int | None, user_songs: list[MusicData]
    ) -> str | None:
        """
        Resolve the user's vibe preference for AI tag extraction.

        Priority:
        1. If user_id is provided, look up their vibe in cache/DB
        2. If user_id is None, check all vibes in memory cache
        3. If no vibe is found, return None (AI prompt proceeds without context)
        """
        # Try explicit user_id first
        if user_id is not None:
            # Memory cache
            vibe = self.player_service.state.user_vibes.get(user_id)
            if vibe:
                return vibe

            # Fallback to VibeRepository (SQLite)
            if self.vibe_repo:
                vibe = self.vibe_repo.get_vibe(user_id)
                if vibe:
                    self.player_service.state.user_vibes[user_id] = vibe
                    return vibe

            return None

        # No user_id — try vibes from memory cache (any user)
        if self.player_service.state.user_vibes:
            # Return the first vibe found (primary listener)
            return next(iter(self.player_service.state.user_vibes.values()))

        return None

    # ── Validación y entry point ───────────────────────────────────

    def _remaining_songs(self) -> int:
        """Calcula cuántas canciones quedan por reproducir desde current_index."""
        queue_len = len(self.player_service.state.queue)
        if queue_len == 0:
            return 0

        current_index = self.player_service.state.current_index
        if current_index < 0:
            current_index = 0
        if current_index >= queue_len:
            return 0

        return queue_len - current_index - 1

    def _is_in_cooldown(self, cooldown_seconds: int | None = None) -> bool:
        """Retorna True si todavía no pasó el cooldown entre generaciones."""
        if self._last_generation_at is None:
            return False

        if cooldown_seconds is None:
            cooldown_seconds = self._generation_cooldown_seconds

        elapsed = time.monotonic() - self._last_generation_at
        return elapsed < cooldown_seconds

    async def ensure_recommendations(
        self,
        count: int = 3,
        min_user_songs_required: int | None = None,
        remaining_songs_threshold: int | None = None,
        generation_cooldown_seconds: int | None = None,
        user_id: int | None = None,
    ) -> None:
        """
        Entry point público — orquesta la cascada de recomendaciones.

        Validaciones:
        1. Flag generate_ai_recommendations debe estar activo
        2. No debe haber una generación en curso
        3. Debe haber suficientes canciones de usuario (mínimo 3)
        4. Debe cumplirse umbral de cola y cooldown

        Args:
            user_id: Discord user ID. Used to look up the user's vibe preference
                     for Level 3 AI tag extraction. If None, infers from queue.
        """
        print(
            "[AI_RECOMMENDATIONS] Init: "
            f"count={count}, "
            f"min_user_songs_required={min_user_songs_required}, "
            f"remaining_songs_threshold={remaining_songs_threshold}, "
            f"generation_cooldown_seconds={generation_cooldown_seconds}"
        )

        # Normalizar count
        if count < 1:
            count = 1

        # Resolver parámetros con defaults del servicio
        if min_user_songs_required is None:
            min_user_songs_required = self._min_user_songs_required
        if min_user_songs_required < 1:
            min_user_songs_required = 1

        if remaining_songs_threshold is None:
            remaining_songs_threshold = self._remaining_songs_threshold
        if remaining_songs_threshold < 0:
            remaining_songs_threshold = 0

        if generation_cooldown_seconds is None:
            generation_cooldown_seconds = self._generation_cooldown_seconds
        if generation_cooldown_seconds < 0:
            generation_cooldown_seconds = 0

        print(
            "[AI_RECOMMENDATIONS] Params resolved: "
            f"count={count}, "
            f"min_user_songs_required={min_user_songs_required}, "
            f"remaining_songs_threshold={remaining_songs_threshold}, "
            f"generation_cooldown_seconds={generation_cooldown_seconds}"
        )

        # Validar feature flag
        if not self.player_service.state.generate_ai_recommendations:
            print("[AI_RECOMMENDATIONS] Skip: feature desactivada")
            return

        # Evitar generar mientras dure el cooldown
        if self._is_in_cooldown(generation_cooldown_seconds):
            print("[AI_RECOMMENDATIONS] Skip: cooldown activo")
            return

        # Generar solo cuando la cola está baja
        remaining_songs = self._remaining_songs()
        if remaining_songs > remaining_songs_threshold:
            print(
                f"[AI_RECOMMENDATIONS] Skip: remaining_songs={remaining_songs} "
                f"> threshold={remaining_songs_threshold}"
            )
            return

        # Evitar ejecuciones simultáneas
        if self._is_generating:
            print("[AI_RECOMMENDATIONS] Skip: generación en curso")
            return

        # Obtener canciones del usuario (source="user")
        user_songs = [
            song for song in self.player_service.state.main_queue
            if song.get("source") == "user"
        ]

        # Validar mínimo de canciones de usuario
        if len(user_songs) < min_user_songs_required:
            print(
                f"[AI_RECOMMENDATIONS] Skip: user_songs={len(user_songs)} "
                f"< required={min_user_songs_required}"
            )
            return

        # Activar lock
        self._is_generating = True
        try:
            await self._generate_and_add_recommendations(user_songs, count=count, user_id=user_id)
            self._last_generation_at = time.monotonic()
            print("[AI_RECOMMENDATIONS] Generation completed")
        except Exception as e:
            print(f"[AI_RECOMMENDATIONS] Error during generation: {e}")
        finally:
            self._is_generating = False

    # ── Cascade: three-level recommendation engine ──────────────────

    async def _generate_and_add_recommendations(
        self, user_songs: list[MusicData], count: int, user_id: int | None = None
    ) -> None:
        """
        Orquesta la cascada de niveles y agrega resultados a la queue.

        Cada nivel se ejecuta solo si el anterior no alcanzó `count` candidatos
        y su flag correspondiente está habilitado.
        """
        # Batch-load rejected keys for dedup filtering
        self._rejected_keys = self.rejected_repo.get_all_rejected_keys() if self.rejected_repo else None

        try:
            # Extraer seeds — últimos 5 títulos y artistas
            seeds = user_songs[-5:]
            seed_artists = list({
                song.get("uploader", "").strip()
                for song in seeds
                if song.get("uploader", "").strip()
            })

            # Resolver vibe del usuario para Levels 2b y 3
            vibe = self._resolve_vibe(user_id, user_songs)
            if vibe:
                print(f"[AI_RECOMMENDATIONS] Using vibe: {vibe}")

            candidates: list[LastFmTrack] = []

            # ── Level 1: track.getSimilar ─────────────────────────────
            if self._level_1_enabled:
                level1 = await self._cascade_level_tracks(seeds, count)
                candidates.extend(level1)
                candidates = self._dedupe_candidates(candidates)
                print(f"[AI_RECOMMENDATIONS] Level 1 (track similar): {len(candidates)} unique candidates after queue dedup")
            else:
                print("[AI_RECOMMENDATIONS] Level 1: DISABLED, skipping")

            # ── Level 2: artist.getSimilar + artist.getTopTracks ──────
            if self._level_2_enabled and len(candidates) < count:
                level2 = await self._cascade_level_artists(seed_artists, count)
                print(f"[AI_RECOMMENDATIONS] Level 2 (artist similar): {len(level2)} new candidates")
                candidates = self._merge_candidates(candidates, level2)
                candidates = self._dedupe_candidates(candidates)
                print(f"[AI_RECOMMENDATIONS] Level 2 total: {len(candidates)} unique candidates after queue dedup")
            else:
                if not self._level_2_enabled:
                    print("[AI_RECOMMENDATIONS] Level 2: DISABLED, skipping")

            # ── Level 2b: vibe tags → tag.getTopTracks ────────────────
            if self._level_2b_enabled and vibe and len(candidates) < count:
                level2b = await self._cascade_level_vibe_tags(vibe, count)
                if level2b:
                    print(f"[AI_RECOMMENDATIONS] Level 2b (vibe tags): {len(level2b)} new candidates")
                    candidates = self._merge_candidates(candidates, level2b)
                    candidates = self._dedupe_candidates(candidates)
                    print(f"[AI_RECOMMENDATIONS] Level 2b total: {len(candidates)} unique candidates after queue dedup")
            else:
                if not self._level_2b_enabled:
                    print("[AI_RECOMMENDATIONS] Level 2b: DISABLED, skipping")

            # ── Level 3: AI tags → tag.getTopTracks ───────────────────
            if self._level_3_enabled and len(candidates) < count:
                seed_titles = [song["title"] for song in seeds]
                level3 = await self._cascade_level_tags(seed_titles, count, vibe=vibe)
                print(f"[AI_RECOMMENDATIONS] Level 3 (AI tags): {len(level3)} new candidates")
                candidates = self._merge_candidates(candidates, level3)
                candidates = self._dedupe_candidates(candidates)
                print(f"[AI_RECOMMENDATIONS] Level 3 total: {len(candidates)} unique candidates after queue dedup")
            else:
                if not self._level_3_enabled:
                    print("[AI_RECOMMENDATIONS] Level 3: DISABLED, skipping")

            if not candidates:
                print("[AI_RECOMMENDATIONS] No candidates from any level")
                return

            # Ordenar por match score (descendente), tracks sin score van al final
            candidates.sort(key=lambda t: (t.get("match") is None, -(t.get("match") or 0)))

            # Tomar los mejores N candidatos (ya deduplicados contra la queue)
            candidates = candidates[:count]
            print(f"[AI_RECOMMENDATIONS] Final candidates to resolve: {len(candidates)}")

            # Resolver cada candidato en YouTube y agregar a la queue
            for track in candidates:
                search_query = self._build_search_query(track)
                music_data = await self._resolve_on_youtube(search_query)
                if music_data and not self._is_duplicate_music_data(music_data):
                    await self.player_service.add_to_playlist(music_data, source="ai")
        finally:
            self._rejected_keys = None

    async def _cascade_level_tracks(
        self, seeds: list[MusicData], count: int
    ) -> list[LastFmTrack]:
        """
        Nivel 1: Para cada seed song, obtener canciones similares via track.getSimilar.

        Retorna hasta `count * 2` candidates para tener margen de deduplicación.
        """
        candidates: list[LastFmTrack] = []

        for song in seeds[:3]:  # Limitar a 3 seeds para no saturar
            artist = song.get("uploader", "").strip()
            title = song.get("title", "").strip()
            if not artist or not title:
                continue

            try:
                similar = await self.lastfm.get_similar_tracks(
                    artist=artist, track=title, limit=count * 2
                )
                candidates.extend(similar)
            except Exception as e:
                print(f"[AI_RECOMMENDATIONS] Level 1 error for '{artist} - {title}': {e}")
                continue

        return candidates

    async def _cascade_level_artists(
        self, seed_artists: list[str], count: int
    ) -> list[LastFmTrack]:
        """
        Nivel 2: Para cada seed artist, obtener artistas similares y sus top tracks.

       Combina artist.getSimilar → artist.getTopTracks para cada artista similar.
        """
        candidates: list[LastFmTrack] = []

        for artist in seed_artists[:3]:  # Limitar a 3 artistas
            try:
                # Obtener artistas similares
                similar_artists = await self.lastfm.get_similar_artists(
                    artist=artist, limit=5
                )

                # Tomar top tracks de los 3 artistas más similares
                for similar_artist in similar_artists[:3]:
                    top_tracks = await self.lastfm.get_artist_top_tracks(
                        artist=similar_artist["name"], limit=5
                    )
                    candidates.extend(top_tracks)

            except Exception as e:
                print(f"[AI_RECOMMENDATIONS] Level 2 error for artist '{artist}': {e}")
                continue

        return candidates

    async def _cascade_level_tags(
        self, seed_titles: list[str], count: int, vibe: str | None = None
    ) -> list[LastFmTrack]:
        """
        Nivel 3: AI extrae tags de género/mood → tag.getTopTracks para cada tag.

        El AI NO genera títulos de canciones — solo extrae tags.
        """
        tag_extraction = await self._extract_tags_with_ai(seed_titles, vibe=vibe)
        if not tag_extraction or not tag_extraction.get("tags"):
            print("[AI_RECOMMENDATIONS] Level 3: AI returned no tags")
            return []

        tags = tag_extraction["tags"]
        print(f"[AI_RECOMMENDATIONS] Level 3: AI extracted tags: {tags}")

        candidates: list[LastFmTrack] = []
        for tag in tags[:3]:  # Limitar a 3 tags
            try:
                tracks = await self.lastfm.get_top_tracks_by_tag(
                    tag=tag, limit=count
                )
                candidates.extend(tracks)
            except Exception as e:
                print(f"[AI_RECOMMENDATIONS] Level 3 error for tag '{tag}': {e}")
                continue

        return candidates

    async def _cascade_level_vibe_tags(
        self, vibe: str, count: int
    ) -> list[LastFmTrack]:
        """
        Nivel 2b: Extrae tags del vibe del usuario (sin IA) y busca tracks.

        Usa _extract_tags_from_vibe para parsear el vibe string en tags,
        luego consulta tag.getTopTracks para cada tag.
        """
        vibe_tags = self._extract_tags_from_vibe(vibe)
        if not vibe_tags:
            return []

        print(f"[AI_RECOMMENDATIONS] Level 2b (vibe tags): {vibe_tags}")
        candidates: list[LastFmTrack] = []
        for tag in vibe_tags[:3]:
            try:
                tracks = await self.lastfm.get_top_tracks_by_tag(tag=tag, limit=count)
                candidates.extend(tracks)
            except Exception as e:
                print(f"[AI_RECOMMENDATIONS] Level 2b error for tag '{tag}': {e}")
                continue

        return candidates

    def _merge_candidates(
        self, existing: list[LastFmTrack], new: list[LastFmTrack]
    ) -> list[LastFmTrack]:
        """Merge new candidates into existing list, skipping duplicates by candidate key."""
        existing_keys = {self._candidate_key(t) for t in existing}
        for track in new:
            if self._candidate_key(track) not in existing_keys:
                existing.append(track)
                existing_keys.add(self._candidate_key(track))
        return existing

    # ── AI tag extraction (Level 3 only) ───────────────────────────

    async def _extract_tags_with_ai(
        self, seed_titles: list[str], vibe: str | None = None
    ) -> AITagExtraction | None:
        """
        Usa HuggingFace para extraer genre/mood tags de las canciones semilla,
        CONSTREÑIDOS a tags que realmente existen en Last.fm.

        El flujo es:
        1. Traer los top tags de Last.fm (tags válidos, reales)
        2. Armar el prompt indicando que la IA SOLO puede elegir de esa lista
        3. Parsear la respuesta y verificar contra los tags válidos
        4. Los tags que no están en la lista válida se descartan

        Esto evita que la IA genere tags inexistentes que Last.fm no pueda resolver.
        """
        if not seed_titles:
            return None

        # ── Paso 1: Obtener tags válidos de Last.fm ────────────────
        valid_tags: list[str] = []
        try:
            valid_tags = await self.lastfm.get_top_tags(limit=self._top_tags_limit)
        except Exception as e:
            print(f"[HF_AI] Error fetching top tags from Last.fm: {e}")

        if not valid_tags:
            print("[HF_AI] No valid tags from Last.fm — falling back to unconstrained extraction")
        else:
            print(f"[HF_AI] Loaded {len(valid_tags)} valid tags from Last.fm")
            print(f"[HF_AI] Top tags result: {valid_tags}")

        # ── Paso 2: Armar prompt con restricción ───────────────────
        songs_str = ", ".join(seed_titles)
        prompt = f"""Based on these songs: {songs_str}."""

        if vibe:
            prompt += f" The listener's vibe is: {vibe}."

        if valid_tags:
            # Solo los primeros 80 tags para no inflar demasiado el prompt
            tags_str = ", ".join(valid_tags[:80])
            prompt += f"""

You MUST choose tags ONLY from this list of valid Last.fm tags:
{tags_str}

Select 3-5 tags from the list above that best match the songs and vibe.
Output format rules:
- Return ONLY tags from the allowed list, one per line.
- Only tags, no explanation or logic reasoning
- All lowercase.
- No numbering.
- No explanations.
- No markdown.
- Do NOT invent tags that are not in the list."""
        else:
            # Fallback sin restricción si Last.fm no respondió
            prompt += """
Extract exactly 3-5 music genre tags that best describe these songs.
Output format rules:
- Return ONLY lowercase genre/mood tags (e.g. rock, indie, melancholic, upbeat).
- Only tags, no explanation or logic reasoning
- One tag per line.
- No numbering.
- No explanations.
- No markdown."""

        # ── Paso 3: Llamar a la IA ─────────────────────────────────
        for attempt in range(1, self._hf_max_retries + 1):
            try:
                response = await asyncio.wait_for(
                    asyncio.to_thread(self._request_hf_tag_extraction, prompt),
                    timeout=self._hf_timeout_seconds,
                )
                print(f"[HF_AI] Tag extraction response: {response}")

                raw_tags = self._parse_ai_tags(response)
                if raw_tags:
                    # ── Paso 4: Filtrar contra tags válidos ──────
                    if valid_tags:
                        valid_set = set(valid_tags)
                        filtered = [t for t in raw_tags if t in valid_set]
                        if filtered:
                            print(f"[HF_AI] Tags after validation: {filtered} (discarded: {[t for t in raw_tags if t not in valid_set]})")
                            return AITagExtraction(tags=filtered, mood=filtered[-1] if len(filtered) > 1 else None)
                        else:
                            print(f"[HF_AI] All tags rejected by validation: {raw_tags}")
                    else:
                        # Sin tags válidos, confiar en lo que parseamos
                        return AITagExtraction(tags=raw_tags, mood=raw_tags[-1] if len(raw_tags) > 1 else None)

                print("[HF_AI] Parsed empty tags")

            except TimeoutError:
                print(f"[HF_AI] Timeout (attempt {attempt}/{self._hf_max_retries})")
            except Exception as e:
                print(f"[HF_AI] Error (attempt {attempt}/{self._hf_max_retries}): {e}")

            if attempt < self._hf_max_retries:
                await asyncio.sleep(1)

        return None

    def _parse_ai_tags(self, response: str) -> list[str]:
        """Parsea la respuesta del AI para extraer genre/mood tags.

        La IA puede devolver tags separados por newlines O por comas,
        así que spliteamos por ambos y procesamos cada candidato individualmente.
        """
        parsed: list[str] = []

        # Primero separar por newlines, luego cada línea por comas
        for raw_line in response.strip().split("\n"):
            # La IA puede poner múltiples tags en una línea: "pop, alternative, female vocalists"
            for raw_tag in raw_line.split(","):
                tag = raw_tag.strip().lower()
                if not tag:
                    continue

                # Remover prefijos comunes: "1. ", "- ", "• "
                tag = re.sub(r"^\s*(?:\d+[\).:-]?\s*|[-•]\s*)", "", tag).strip()
                if not tag:
                    continue

                # Filtrar líneas de explicación
                noisy_markers = (
                    "genre",
                    "tag",
                    "based on",
                    "these songs",
                    "output",
                    "format",
                    "recommendation",
                )
                if any(marker in tag for marker in noisy_markers):
                    continue

                # Filtrar tags demasiado largos
                if len(tag) > 40:
                    continue

                # Solo palabras válidas como tags (sin puntuación extraña)
                tag = re.sub(r"[^\w\s-]", "", tag).strip()
                tag = re.sub(r"\s+", " ", tag)
                if tag and len(tag) <= 30:
                    parsed.append(tag)

        # Deduplicación preservando orden
        seen: set[str] = set()
        deduped: list[str] = []
        for tag in parsed:
            if tag not in seen:
                seen.add(tag)
                deduped.append(tag)

        return deduped

    def _request_hf_tag_extraction(self, prompt: str) -> str:
        """Llamado síncrono a HuggingFace para extracción de tags."""
        completion = self._hf_client.chat.completions.create(
            model=HF_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=HF_MAX_TOKENS,
        )
        print('\n',completion.choices,'\n')
        return completion.choices[0].message.content or ""

    # ── Deduplication ──────────────────────────────────────────────

    def _candidate_key(self, track: LastFmTrack) -> str:
        """Crea una key de deduplicación para un LastFmTrack: 'artist - title' normalizado."""
        artist = normalize_title(track["artist"])
        title = normalize_title(track["title"])
        return f"{artist}|{title}"

    def _dedupe_candidates(self, candidates: list[LastFmTrack]) -> list[LastFmTrack]:
        """Elimina candidatos duplicados (intra-lote + contra queue actual + contra rechazados)."""
        existing_keys = {
            normalize_title(song.get("title", ""))
            for song in self.player_service.state.main_queue
            if song.get("title")
        }

        seen: set[str] = set()
        filtered: list[LastFmTrack] = []

        for track in candidates:
            key = self._candidate_key(track)
            title_normalized = normalize_title(track["title"])

            if key in seen:
                continue
            if title_normalized in existing_keys:
                print(f"[AI_RECOMMENDATIONS] Skip existing in queue: {track['artist']} - {track['title']}")
                continue

            # Check against rejected songs
            if self._rejected_keys:
                # Check by mbid (exact match, skip None)
                if track.get("mbid") and track["mbid"] in self._rejected_keys["mbids"]:
                    print(f"[AI_RECOMMENDATIONS] Skip rejected by mbid: {track['artist']} - {track['title']}")
                    continue
                # Check by normalized artist|title
                rejected_key = f"{normalize_title(track['artist'])}|{normalize_title(track['title'])}"
                if rejected_key in self._rejected_keys["artist_title_pairs"]:
                    print(f"[AI_RECOMMENDATIONS] Skip rejected by artist|title: {track['artist']} - {track['title']}")
                    continue

            seen.add(key)
            filtered.append(track)

        return filtered

    def _is_duplicate_music_data(self, music_data: MusicData) -> bool:
        """Valida duplicados contra main_queue por id y título normalizado, y contra rechazados por youtube_id."""
        incoming_id = music_data.get("id")
        incoming_title = normalize_title(music_data.get("title", ""))

        # Check against rejected youtube_ids
        if self._rejected_keys and incoming_id in self._rejected_keys["youtube_ids"]:
            return True

        for song in self.player_service.state.main_queue:
            if incoming_id and song.get("id") == incoming_id:
                return True
            if incoming_title and normalize_title(song.get("title", "")) == incoming_title:
                return True

        return False

    # ── YouTube resolution ─────────────────────────────────────────

    @staticmethod
    def _build_search_query(track: LastFmTrack) -> str:
        """
        Construye un query de búsqueda para YouTube a partir de un LastFmTrack.
        Formo: 'Artist - Title' que es el mejor formato para ytsearch.
        """
        return f"{track['artist']} - {track['title']}"

    async def _resolve_on_youtube(self, search_query: str) -> MusicData | None:
        """
        Busca una canción en YouTube y construye el MusicData.

        Recibe un query estructurado como 'Artist - Title' en vez de
        un título crudo del LLM, lo que mejora la precisión de búsqueda.
        """
        yt_opts = {
            "quiet": True,
            "noplaylist": True,
            "extract_flat": True,
        }

        def _search(query: str):
            with yt_dlp.YoutubeDL(yt_opts) as ylp:
                return ylp.extract_info(f"ytsearch1:{query}", download=False)

        try:
            search_res = await asyncio.to_thread(_search, search_query)
            entries = search_res.get("entries", [])

            if not entries:
                print(f"[YOUTUBE_RESOLVE] No results for: {search_query}")
                return None

            video = entries[0]
            music_data: MusicData = {
                "internal_id": uuid.uuid4(),
                "title": video["title"][:99],
                "url": f"https://www.youtube.com/watch?v={video['id']}",
                "uploader": video["uploader"],
                "view_count": video.get("view_count", 0),
                "id": video["id"],
                "source": "ai",
            }
            print(f"[YOUTUBE_RESOLVE] Found: {music_data['title']} (from query: {search_query})")
            return music_data

        except Exception as e:
            print(f"[YOUTUBE_RESOLVE] Error resolving '{search_query}': {e}")
            return None