from __future__ import annotations

import asyncio
import os
import re
import time
from typing import TYPE_CHECKING

import yt_dlp
import uuid
from huggingface_hub import InferenceClient

from ..domain.state import MusicData

if TYPE_CHECKING:
    from ..core.player import MusicPlayerService


class RecommendationService:
    """
    Servicio responsable de generar recomendaciones automáticas de música mediante IA.
    
    Responsabilidades:
    - Validar cuándo generar recomendaciones
    - Evitar ejecuciones simultáneas
    - Obtener seeds desde queue (solo canciones de usuario)
    - Llamar a la IA
    - Obtener canciones mediante yt_dlp
    - Transformar resultados en MusicData
    - Agregar canciones a la queue
    """

    def __init__(self, player_service: MusicPlayerService):
        self.player_service = player_service
        # Configuración inicial del trigger (Fase 1)
        self._min_user_songs_required: int = 3
        self._remaining_songs_threshold: int = 2
        self._generation_cooldown_seconds: int = 90
        self._hf_timeout_seconds: int = 20
        self._hf_max_retries: int = 2
        # Estado runtime para evitar múltiples requests simultáneas
        # NO se persiste en SQLite
        self._is_generating: bool = False
        self._last_generation_at: float | None = None
        # Cliente de Hugging Face
        self._hf_client = InferenceClient(
            api_key=os.environ.get("HF_API_KEY"),
        )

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
    ) -> None:
        """
        Entry point público del servicio para orquestar recomendaciones IA.
        
        Validaciones:
        1. Flag generate_ai_recommendations debe estar activo
        2. No debe haber una generación en curso
        3. Debe haber suficientes canciones de usuario (mínimo 3)
        4. Debe cumplirse umbral de cola y cooldown

        Args:
            count: Cantidad de recomendaciones a solicitar (default: 3)
            min_user_songs_required: Mínimo de canciones de usuario requeridas para generar.
                Si es None, usa la configuración por defecto del servicio.
            remaining_songs_threshold: Umbral de canciones restantes para disparar generación.
                Si es None, usa la configuración por defecto del servicio.
            generation_cooldown_seconds: Cooldown entre generaciones.
                Si es None, usa la configuración por defecto del servicio.
        """
        print(
            "[AI_RECOMMENDATIONS] Init: "
            f"count={count}, "
            f"min_user_songs_required={min_user_songs_required}, "
            f"remaining_songs_threshold={remaining_songs_threshold}, "
            f"generation_cooldown_seconds={generation_cooldown_seconds}"
        )

        # Normalizar count para mantener compatibilidad y evitar requests inválidos
        if count < 1:
            count = 1

        # Resolver parámetros de validación con defaults del servicio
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

        # Validar flag aktiviert
        print(
            "[AI_RECOMMENDATIONS] Validation(feature_flag): "
            f"generate_ai_recommendations={self.player_service.state.generate_ai_recommendations}"
        )
        if not self.player_service.state.generate_ai_recommendations:
            print("[AI_RECOMMENDATIONS] Skip: feature desactivada")
            return

        # Evitar generar mientras dure el cooldown
        print(
            "[AI_RECOMMENDATIONS] Validation(cooldown): "
            f"generation_cooldown_seconds={generation_cooldown_seconds}, "
            f"last_generation_at={self._last_generation_at}"
        )
        if self._is_in_cooldown(generation_cooldown_seconds):
            print("[AI_RECOMMENDATIONS] Skip: cooldown activo")
            return

        # Generar solo cuando la cola está baja
        remaining_songs = self._remaining_songs()
        print(
            "[AI_RECOMMENDATIONS] Validation(remaining_songs): "
            f"remaining_songs={remaining_songs}, "
            f"remaining_songs_threshold={remaining_songs_threshold}"
        )
        if remaining_songs > remaining_songs_threshold:
            print(
                f"[AI_RECOMMENDATIONS] Skip: remaining_songs={remaining_songs} "
                f"> threshold={remaining_songs_threshold}"
            )
            return

        # Evitar ejecuciones simultáneas
        print(
            "[AI_RECOMMENDATIONS] Validation(is_generating): "
            f"is_generating={self._is_generating}"
        )
        if self._is_generating:
            print("[AI_RECOMMENDATIONS] Skip: generación en curso")
            return

        # Obtener canciones del usuario (source="user")
        user_songs = [
            song for song in self.player_service.state.main_queue
            if song.get("source") == "user"
        ]

        # Validar mínimo de canciones de usuario
        print(
            "[AI_RECOMMENDATIONS] Validation(user_songs): "
            f"user_songs={len(user_songs)}, "
            f"min_user_songs_required={min_user_songs_required}"
        )
        if len(user_songs) < min_user_songs_required:
            print(
                f"[AI_RECOMMENDATIONS] Skip: user_songs={len(user_songs)} "
                f"< required={min_user_songs_required}"
            )
            return

        # Activar lock para evitar duplicados
        self._is_generating = True
        try:
            # Ejecutar generación
            await self._generate_and_add_recommendations(user_songs, count=count)
            self._last_generation_at = time.monotonic()
            print("[AI_RECOMMENDATIONS] Generation completed")
        except Exception as e:
            print(f"[AI_RECOMMENDATIONS] Error during generation: {e}")
            self._is_generating = False

        finally:
            # Liberar lock
            self._is_generating = False

    async def _generate_and_add_recommendations(self, user_songs: list[MusicData], count: int) -> None:
        """
        Genera recomendaciones y las agrega a la cola.
        
        Pasos:
        1. Extraer títulos de las últimas 5 canciones de usuario (seeds)
        2. Llamar a la IA para obtener recomendaciones (count)
        3. Buscar cada recomendación con yt_dlp
        4. Transformar resultados en MusicData con source="ai"
        5. Agregar a la cola usando add_to_playlist
        """
        # Extraer últimos 5 títulos como seeds
        seed_titles = [song["title"] for song in user_songs[-5:]]

        # Llamar a la IA
        recommendations = await self._call_ai_for_recommendations(seed_titles, count=count)

        if not recommendations:
            return

        # Deduplicar títulos sugeridos por IA (intra-lote + contra queue actual)
        recommendations = self._dedupe_recommendation_titles(recommendations)
        if not recommendations:
            print("[AI_RECOMMENDATIONS] Skip: recomendaciones vacías luego de dedupe")
            return

        # Buscar y agregar cada recomendación
        for title in recommendations:
            music_data = await self._search_and_build_music_data(title)
            if music_data:
                if self._is_duplicate_music_data(music_data):
                    print(f"[AI_RECOMMENDATIONS] Skip duplicate song: {music_data.get('title')}")
                    continue
                # Agregar como recomendación IA (source="ai")
                await self.player_service.add_to_playlist(music_data, source="ai")

    async def _call_ai_for_recommendations(self, seed_titles: list[str], count: int) -> list[str]:
        """
        Llama a la API de Hugging Face para obtener recomendaciones.

        Args:
            seed_titles: Lista de títulos de canciones del usuario
            count: Cantidad de canciones recomendadas a solicitar

        Returns:
            Lista de títulos de canciones recomendadas
        """
        if not seed_titles:
            return []

        # Construir el prompt
        songs_str = ", ".join(seed_titles)
        prompt = f"""Based on these songs: {songs_str}.
Recommend exactly {count} similar songs.
Output format rules:
- Return ONLY song titles.
- One title per line.
- No numbering.
- No explanations.
- No markdown.
"""

        for attempt in range(1, self._hf_max_retries + 1):
            try:
                response = await asyncio.wait_for(
                    asyncio.to_thread(self._request_hf_recommendations, prompt),
                    timeout=self._hf_timeout_seconds,
                )
                print(f"[HF_AI] Response: {response}")

                songs = self._parse_ai_recommendations(response)
                if songs:
                    return songs[:count]

                print("[HF_AI] Parsed empty recommendations")

            except TimeoutError:
                print(f"[HF_AI] Timeout (attempt {attempt}/{self._hf_max_retries})")
            except Exception as e:
                print(f"[HF_AI] Error (attempt {attempt}/{self._hf_max_retries}): {e}")

            if attempt < self._hf_max_retries:
                await asyncio.sleep(1)

        return []

    def _parse_ai_recommendations(self, response: str) -> list[str]:
        """Parsea y valida la respuesta del LLM para extraer títulos utilizables."""
        parsed: list[str] = []

        for raw_line in response.strip().split("\n"):
            line = raw_line.strip()
            if not line:
                continue

            # Remover prefijos comunes: "1. ", "- ", "• "
            line = re.sub(r"^\s*(?:\d+[\).:-]?\s*|[-•]\s*)", "", line).strip()
            if not line:
                continue

            lower_line = line.lower()

            # Filtrar líneas de explicación típicas del LLM
            noisy_markers = (
                "recommendation",
                "recommendations",
                "based on",
                "similar songs",
                "these songs",
                "output",
                "format",
            )
            if any(marker in lower_line for marker in noisy_markers):
                continue

            # Filtrar líneas demasiado largas (probable explicación)
            if len(line) > 120:
                continue

            parsed.append(line)

        # Deduplicación básica preservando orden
        seen: set[str] = set()
        deduped: list[str] = []
        for title in parsed:
            key = self._normalize_title(title)
            if not key or key in seen:
                continue
            seen.add(key)
            deduped.append(title)

        return deduped

    def _normalize_title(self, title: str) -> str:
        """Normaliza un título para comparaciones de deduplicación."""
        lowered = title.lower().strip()
        lowered = re.sub(r"\s+", " ", lowered)
        lowered = re.sub(r"[^\w\s]", "", lowered)
        return lowered.strip()

    def _dedupe_recommendation_titles(self, recommendations: list[str]) -> list[str]:
        """Elimina duplicados intra-lote y títulos que ya existen en la cola actual."""
        existing_titles = {
            self._normalize_title(song.get("title", ""))
            for song in self.player_service.state.main_queue
            if song.get("title")
        }

        seen_batch: set[str] = set()
        filtered: list[str] = []

        for title in recommendations:
            normalized = self._normalize_title(title)
            if not normalized:
                continue
            if normalized in existing_titles:
                print(f"[AI_RECOMMENDATIONS] Skip existing title: {title}")
                continue
            if normalized in seen_batch:
                print(f"[AI_RECOMMENDATIONS] Skip duplicate recommendation title: {title}")
                continue
            seen_batch.add(normalized)
            filtered.append(title)

        return filtered

    def _is_duplicate_music_data(self, music_data: MusicData) -> bool:
        """Valida duplicados de canción contra main_queue por id y título normalizado."""
        incoming_id = music_data.get("id")
        incoming_title = self._normalize_title(music_data.get("title", ""))

        for song in self.player_service.state.main_queue:
            if incoming_id and song.get("id") == incoming_id:
                return True
            if incoming_title and self._normalize_title(song.get("title", "")) == incoming_title:
                return True

        return False

    def _request_hf_recommendations(self, prompt: str) -> str:
        """Llamado síncrono a Hugging Face, ejecutado en thread para no bloquear el event loop."""
        completion = self._hf_client.chat.completions.create(
            model="mistralai/Mistral-7B-Instruct-v0.2:featherless-ai",
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            max_tokens=150,
        )
        return completion.choices[0].message.content or ""

    async def _search_and_build_music_data(self, title: str) -> MusicData | None:
        """
        Busca una canción en YouTube y construye el MusicData.

        Args:
            title: Título de la canción a buscar

        Returns:
            MusicData con source="ai" o None si no se encuentra
        """
        yt_opts = {
            "quiet": True,
            "noplaylist": True,
            "extract_flat": True,
        }

        def _search(search: str):
            with yt_dlp.YoutubeDL(yt_opts) as ylp:
                return ylp.extract_info(f"ytsearch1:{search}", download=False)

        try:
            search_res = await asyncio.to_thread(_search, title)
            entries = search_res.get("entries", [])

            if not entries:
                print(f"[SEARCH_AI] No results for: {title}")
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
            print(f"[SEARCH_AI] Found: {music_data['title']}")
            return music_data

        except Exception as e:
            print(f"[SEARCH_AI] Error searching '{title}': {e}")
            return None
