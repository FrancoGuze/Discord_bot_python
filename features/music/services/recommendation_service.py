from __future__ import annotations

import asyncio
import os
from typing import TYPE_CHECKING

import yt_dlp
import uuid
from huggingface_hub import InferenceClient

from ..types import MusicData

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
        # Estado runtime para evitar múltiples requests simultáneas
        # NO se persiste en SQLite
        self._is_generating: bool = False
        # Cliente de Hugging Face
        self._hf_client = InferenceClient(
            api_key=os.environ.get("HF_API_KEY"),
        )

    async def ensure_recommendations(self) -> None:
        """
        Método principal que verifica si se deben generar recomendaciones.
        
        Validaciones:
        1. Flag generate_ai_recommendations debe estar activo
        2. No debe haber una generación en curso
        3. Debe haber suficientes canciones de usuario (mínimo 3)
        """
        # Validar flag aktiviert
        if not self.player_service.state.generate_ai_recommendations:
            return

        # Evitar ejecuciones simultáneas
        if self._is_generating:
            return

        # Obtener canciones del usuario (source="user")
        user_songs = [
            song for song in self.player_service.state.main_queue
            if song.get("source") == "user"
        ]

        # Validar mínimo de canciones de usuario
        if len(user_songs) < 3:
            return

        # Activar lock para evitar duplicados
        self._is_generating = True
        try:
            # Ejecutar generación
            await self._generate_and_add_recommendations(user_songs)
        finally:
            # Liberar lock
            self._is_generating = False

    async def _generate_and_add_recommendations(self, user_songs: list[MusicData]) -> None:
        """
        Genera recomendaciones y las agrega a la cola.
        
        Pasos:
        1. Extraer títulos de las últimas 5 canciones de usuario (seeds)
        2. Llamar a la IA para obtener recomendaciones
        3. Buscar cada recomendación con yt_dlp
        4. Transformar resultados en MusicData con source="ai"
        5. Agregar a la cola usando add_to_playlist
        """
        # Extraer últimos 5 títulos como seeds
        seed_titles = [song["title"] for song in user_songs[-5:]]

        # Llamar a la IA
        recommendations = await self._call_ai_for_recommendations(seed_titles)

        if not recommendations:
            return

        # Buscar y agregar cada recomendación
        for title in recommendations:
            music_data = await self._search_and_build_music_data(title)
            if music_data:
                # Agregar como recomendación IA (source="ai")
                await self.player_service.add_to_playlist(music_data, source="ai")

    async def _call_ai_for_recommendations(self, seed_titles: list[str]) -> list[str]:
        """
        Llama a la API de Hugging Face para obtener recomendaciones.

        Args:
            seed_titles: Lista de títulos de canciones del usuario

        Returns:
            Lista de títulos de canciones recomendadas
        """
        if not seed_titles:
            return []

        # Construir el prompt
        songs_str = ", ".join(seed_titles)
        prompt = f"""Based on these songs: {songs_str}.
Recommend 3 similar songs.
Return only the song titles, one per line.
Do not include any additional text."""

        try:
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

            response = completion.choices[0].message.content
            print(f"[HF_AI] Response: {response}")

            # Parsear la respuesta (una canción por línea)
            songs = []
            for line in response.strip().split("\n"):
                line = line.strip()
                # Limpiar números al inicio (ej: "1. Song Title" -> "Song Title")
                if line and not line.startswith("#"):
                    # Remover prefijos como "1.", "- ", etc.
                    clean_line = line.lstrip("0123456789.- ").strip()
                    if clean_line:
                        songs.append(clean_line)

            return songs[:3]  # Máximo 3 recomendaciones

        except Exception as e:
            print(f"[HF_AI] Error: {e}")
            return []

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
            }
            print(f"[SEARCH_AI] Found: {music_data['title']}")
            return music_data

        except Exception as e:
            print(f"[SEARCH_AI] Error searching '{title}': {e}")
            return None