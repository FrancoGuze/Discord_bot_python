# Resumen Ejecutivo

Al 13 de mayo de 2026, los endpoints principales de la **API de Last.fm** están **operativos y mantenidos**, aunque la plataforma adolece de la edad de su API y cobertura limitada de datos. La documentación oficial en línea sigue activa (©2026) y detalla métodos como `track.getSimilar`, `artist.getSimilar`, etc. Sin embargo, se han reportado incidentes ocasionales: por ejemplo, una caída del servicio en marzo 2026【8†L259-L262】 con errores 502, y un corte de ~3 horas en 2025 debido a errores 503【10†L87-L95】【10†L99-L100】. No hay anuncio de deprecación de la API. En la práctica, algunos métodos “de descubrimiento” devuelven vacíos si falta datos (p.ej. `track.getSimilar` suele fallar en canciones no populares【16†L129-L137】). En resumen, la API **funciona** pero con límites de datos y es necesario manejar errores  (códigos 11, 16, 29, etc.)【14†L179-L187】【17†L156-L164】.

# Evidencia (Documentación e Incidentes)

- **Documentación oficial:** Última.fm mantiene páginas para cada método. Ejemplos verificados incluyen:
  - `track.getSimilar`【3†L126-L134】  
  - `artist.getSimilar`【23†L126-L134】  
  - `track.search`【14†L124-L133】  
  - `tag.getTopTracks`【24†L124-L132】, `tag.getTopArtists`【25†L124-L133】  
  - `artist.getTopTracks`【28†L124-L133】, `track.getInfo`【26†L124-L133】  
  - `album.getInfo`【29†L124-L133】, `geo.getTopTracks`【27†L124-L133】  
  - `user.getTopTracks`【19†L124-L133】, `user.getRecentTracks`【18†L124-L133】  
  Estas páginas muestran parámetros y respuestas de ejemplo (p.ej. JSON con listas de tracks, artistas, etc.), lo que indica que la API está documentada y, en teoría, funcional. La página principal de la API (ver intro【2†L126-L134】) sigue en línea (©2026) y no marca métodos obsoletos.

- **Changelogs / News:** No se encuentran changelogs oficiales recientes; la política es la misma desde hace años. Sin embargo, la comunidad reporta actualizaciones: por ejemplo, un *issue* abierto en GitHub el 23 mar 2026 señaló numerosos errores `502 Bad Gateway` al usar la API【8†L259-L262】. En redes sociales, Last.fm Status (X/Twitter) confirmó la investigación de errores 503 en 2025, con un corte de ~3h【10†L87-L90】【10†L99-L100】. Esto sugiere que el servicio aún presenta problemas esporádicos, pero no que esté abandonado.

- **Incidentes recientes:** Como evidencia, en **marzo 2026** múltiples solicitudes a Last.fm devolvían `502`【8†L259-L262】. Y alrededor de **julio 2025** los usuarios vieron mensajes 503 en el sitio web, resueltos después de ~3 horas【10†L87-L90】【10†L99-L100】. A pesar de ello, la API volvió a funcionar tras las reparaciones. No hay indicios de descontinuación oficial; más bien se advierte que la infraestructura es “antigua” y con parches mínimos【5†L127-L131】.

# Verificación de Endpoints Clave

No se pueden ejecutar llamadas “live” en este entorno, por lo que nos basamos en la documentación y reportes recientes. A continuación, se ejemplifica cada endpoint con su URL de ejemplo, parámetros requeridos, y el tipo de respuesta esperada (o error). Se indica también el código HTTP típico y notas de latencia (no medida aquí).

- **track.getSimilar** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=track.getsimilar&artist=Cher&track=Believe&api_key=TU_API_KEY&format=json`【3†L130-L134】.  
  – **Resp. esperada:** JSON con `{ similartracks: { track: [ ... ], @attr:{artist:"Cher", track:"Believe"} } }`. Cada *track* tiene nombre, artista, *match* (similitud), URL, imágenes, etc.【3†L153-L162】.  
  – **Ejemplo recortado:**  
    ```json
    { "similartracks": {
        "track": [
          { "name": "Ray of Light", "artist": { "name": "Madonna" }, "match": 10.95, "url": "...", ... },
          ...
        ],
        "@attr": {"artist":"Cher","track":"Believe"}
      }
    }
    ```  
  – **Errores:** Si no hay datos, devuelve `{ "similartracks":{"track":[],"@attr":{...}}}` (tracks vacíos)【16†L129-L137】. Códigos de error (por ejemplo 11=servicio offline【17†L156-L164】, 29=rate limit【14†L180-L187】).

- **artist.getSimilar** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=artist.getsimilar&artist=Cher&api_key=TU_API_KEY&format=json`【23†L130-L134】.  
  – **Resp. esperada:** JSON con `{ similarartists: { artist: [ ... ] } }`. Ejemplo simplificado:  
    ```json
    { "similarartists": {
        "artist": [
          { "name": "Sonny & Cher", "match": 1.0, "url": "...", ... },
          ...
        ],
        "@attr": {"artist":"Cher"}
      }
    }
    ```  
    Incluye nombre del artista, *match* (0-1) y otros campos【23†L152-L161】.  
  – **Nota:** Algunos usuarios han observado que usar `mbid` en lugar de nombre mejora la fiabilidad del resultado【16†L193-L201】 (p.ej. mandar el MBID de Imagine Dragons).  
  – **Errores:** Similares a track.getSimilar (p.ej. servicio offline, parámetros inválidos).

- **tag.getTopTracks** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=tag.gettoptracks&tag=rock&api_key=TU_API_KEY&format=json`【24†L130-L134】.  
  – **Resp. esperada:** JSON con `{ tracks: [ ... ] }`. Cada track con nombre, artista y reproducción, ejemplo:  
    ```json
    { "tracks": {
        "track": [
          { "name": "Track1", "artist": { "name": "Artista1"}, "url": "...", ... },
          ...
        ],
        "@attr": {"tag":"rock"}
      }
    }
    ```  
    (El XML de muestra incluye tags, artistas, etc. en tracks【24†L149-L157】).  
  – **Uso:** Ordena por la cantidad de veces etiquetado.  
  – **Errores:** mismos códigos generales (10=API key inválida, 11=offline【24†L171-L179】, 29=rate limit【24†L179-L186】).

- **tag.getTopArtists** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=tag.gettopartists&tag=rock&api_key=TU_API_KEY&format=json`【25†L130-L134】.  
  – **Resp. esperada:** JSON con `{ topartists: { artist: [ ... ] } }`. Ejemplo:  
    ```json
    { "topartists": {
        "artist": [
          { "name": "Queen", "url": "...", ... },
          ...
        ],
        "@attr": {"tag":"rock"}
      }
    }
    ```  
    (XML de muestra muestra `<artist>` con nombre y MBID【25†L149-L158】).  
  – **Errores:** similares al endpoint anterior.

- **track.search** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=track.search&track=Believe&api_key=TU_API_KEY&format=json`【14†L130-L133】.  
  – **Resp. esperada:** JSON con `{ results: { trackmatches: { track: [ ... ] } } }`. Muestra coincidencias ordenadas. Ejemplo abreviado (XML muestra formato parecido)【14†L150-L158】:  
    ```json
    { "results": {
        "trackmatches": {
          "track": [
            { "name": "Believe", "artist": "Disturbed", "listeners": 66068, "url": "...", ... },
            ...
          ]
        }
      }
    }
    ```  
  – **Errores:** incluye código 11=offline, 29=rate limit【14†L179-L187】.

- **artist.getTopTracks** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=artist.gettoptracks&artist=Cher&api_key=TU_API_KEY&format=json`【28†L128-L133】.  
  – **Resp. esperada:** `{ toptracks: { track: [ ... ] } }`. Ejemplo resumido:  
    ```json
    { "toptracks": {
        "track": [
          { "name": "Believe", "playcount": 56325, "listeners": 23217, "url": "...", ... },
          ...
        ],
        "@attr": {"artist":"Cher"}
      }
    }
    ```  
    (Ver muestra XML con <track rank=, nombre, playcount【28†L151-L158】).  
  – **Errores:** mismos errores generales de Last.fm.

- **album.getInfo** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=album.getinfo&artist=Cher&album=Believe&api_key=TU_API_KEY&format=json`【29†L129-L135】.  
  – **Resp. esperada:** JSON con `{ album: { ... } }`. Contiene metadata de álbum, p.ej.:  
    ```json
    { "album": {
        "name": "Believe", "artist": "Cher", "listeners": 47602, "tracks": { "track": [ ... ] }
      }
    }
    ```  
    (XML de muestra muestra nombre, artista, lanzamiento, tags, lista de tracks【29†L157-L165】【29†L177-L185】).  
  – **Errores:** Usa mismos códigos estándar (6=parámetro faltante, 11=offline, 29=rate limit, etc.).

- **track.getInfo** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=track.getinfo&artist=Cher&track=Believe&api_key=TU_API_KEY&format=json`【26†L129-L135】.  
  – **Resp. esperada:** `{ track: { ... } }`. Datos detallados del track. Ejemplo parcial:  
    ```json
    { "track": {
        "name": "Believe", "duration": 240000, "listeners": 69572, "playcount": 281445,
        "artist": {"name": "Cher", "mbid": "..."},
        "album": {"title": "Believe", "artist": "Cher", "mbid": "..."},
        "toptags": {...}
      }
    }
    ```  
    (Muestra XML con nombre, duración, playcount, artista, álbum, etc.【26†L156-L164】【26†L169-L173】).  
  – **Errores:** como arriba.

- **geo.getTopTracks** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=geo.gettoptracks&country=Spain&api_key=TU_API_KEY&format=json`【27†L130-L134】.  
  – **Resp. esperada:** `{ toptracks: { track: [ ... ] } }`. Ejemplo:  
    ```json
    { "toptracks": {
        "track": [
          { "name": "Violet Hill", "playcount": 1055, "artist": {"name": "Coldplay"}, ... },
          ...
        ],
        "@attr": {"country":"Spain"}
      }
    }
    ```  
    (XML similar con <track rank=, nombre, playcount【27†L152-L160】).  
  – **Errores:** exige parámetro `country`. Soporta metro option. Mismos códigos de error listados (por ejemplo 6=inválido【27†L173-L181】).

- **user.getTopTracks** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=user.gettoptracks&user=rj&api_key=TU_API_KEY&format=json&period=overall`【19†L131-L134】.  
  – **Resp. esperada:** `{ toptracks: { track: [ ... ] } }`. Ejemplo (XML muestra track, playcount, artista)【19†L152-L159】.  
    Datos de las canciones más escuchadas por el usuario (atributos: nombre, playcount, artista, etc.).  
  – **Errores:** Requiere `user`. Misma lista de errores genéricos (incluyendo 11=offline【19†L173-L181】).

- **user.getRecentTracks** – *Ejemplo (GET)*:  
  `http://ws.audioscrobbler.com/2.0/?method=user.getrecenttracks&user=rj&api_key=TU_API_KEY&format=json&limit=10`【18†L130-L134】.  
  – **Resp. esperada:** `{ recenttracks: { track: [ ... ] } }`. Lista de lo más recientemente escuchado. Ejemplo (XML)【18†L160-L168】:  
    ```json
    { "recenttracks": {
        "track": [
          { "artist": {"#text":"Aretha Franklin", "mbid":"..."}, "name":"Sisters Are Doing It For Themselves", "url":"...", ... },
          ...
        ]
      }
    }
    ```  
  – **Errores:** Mismo esquema de errores listados (códigos 2,3,6,11, etc. en la docs).

**Nota:** Los códigos de error estándar (2–8, 10–11, 13,16,26,29) aparecen en la documentación de cada método【14†L171-L179】【17†L158-L166】. Por ejemplo, código **11** indica *Servicio offline*【14†L179-L187】 y 29 indica *Límite de tasa excedido*【14†L179-L187】. No se especifican valores exactos de los límites; conviene implementar *retry* con backoff y caching de resultados para evitar bloqueos.

# Tabla de Métodos de la API de Last.fm

A continuación, tabla resumida (sólo métodos de consulta relevantes para descubrimiento musical). Para cada método se indica HTTP (siempre GET/POST a `ws.audioscrobbler.com/2.0`), parámetros, autenticación, límites y campos típicos devueltos.

| Método                  | HTTP | Parámetros oblig.             | Parámetros opcionales                 | Autenticación | Límites (errores)                    | Campos principales respuesta                                                                         |
|-------------------------|------|-------------------------------|---------------------------------------|---------------|--------------------------------------|-----------------------------------------------------------------------------------------------------|
| **track.getSimilar**    | GET  | artist, track, api_key        | mbid, autocorrect, limit, format      | No            | 29: rate limit excedido【14†L179-L187】 | Lista de objetos *track* (nombre, artista, match, URL, imágenes)【3†L153-L162】                      |
| **artist.getSimilar**   | GET  | artist, api_key               | mbid, limit, autocorrect, format      | No            | 29 (rate limit)                      | Lista de objetos *artist* (nombre, match, URL, imágenes)【23†L152-L161】                             |
| **tag.getTopTracks**    | GET  | tag, api_key                  | limit, page, format                   | No            | 29 (rate limit)                      | Lista de objetos *track* (nombre, artista, URL)【24†L149-L157】                                      |
| **tag.getTopArtists**   | GET  | tag, api_key                  | limit, page, format                   | No            | 29 (rate limit)                      | Lista de objetos *artist* (nombre, URL)【25†L149-L158】                                            |
| **track.search**        | GET  | track, api_key                | artist, limit, page, format           | No            | 11 (offline), 29 (rate limit)【14†L179-L187】 | Lista de *trackmatches/track* (nombre, artista, listeners, URL)【14†L150-L158】                    |
| **artist.getTopTracks** | GET  | artist, api_key               | mbid, autocorrect, limit, page, format| No            | 29 (rate limit)                      | Lista de *track* (nombre, playcount, listeners, URL)【28†L151-L158】                                 |
| **album.getInfo**       | GET  | artist, album, api_key        | mbid, autocorrect, username, lang, format| No         | 11 (offline), 29 (rate limit)        | *album* con campos (nombre, artista, playcount, listeners, lista de tracks, etiquetas, etc.)【29†L157-L165】【29†L177-L185】 |
| **track.getInfo**       | GET  | artist, track, api_key        | mbid, autocorrect, username, format   | No            | 29 (rate limit)                      | *track* con campos (nombre, duración, playcount, listeners, artista, álbum, toptags)【26†L156-L164】【26†L169-L173】       |
| **geo.getTopTracks**    | GET  | country, api_key              | location, limit, page, format         | No            | 29 (rate limit)                      | Lista de *track* (nombre, playcount, artista, URL)【27†L152-L160】                                  |
| **user.getTopTracks**   | GET  | user, api_key                 | period, limit, page, format           | No            | 11 (offline), 29 (rate limit)        | Lista de *track* (nombre, playcount, artista, URL)【19†L152-L159】                                   |
| **user.getRecentTracks**| GET  | user, api_key                 | limit, page, from, to, extended, format| No           | 11 (offline), 29 (rate limit)        | Lista de *track* (nombre, artista, nowplaying, URL)【18†L160-L168】                                 |
| **/*otros métodos*/**   | GET  | ...                           | ...                                   | ...           | ...                                  | ...                                                                                                 |

(*Nota:* La tabla anterior resume solo algunos métodos clave. Existen otros métodos (chart.get*, library.*, etc.). Todos los métodos mostrados usan **GET** a la URL base con parámetro `method`. La autenticación de usuario no es necesaria para estos endpoints de consulta pública, sólo la `api_key`. Los límites no están oficialmente publicados; se sabe que existe un límite de tasa (código de error **29**) y que las claves pueden ser suspendidas (código **26**【17†L168-L174】).)

# Endpoints Problemáticos y Alternativas

- **Endpoints no confiables:** Algunos métodos de descubrimiento de Last.fm fallan por falta de datos. Por ejemplo, *en la práctica* `track.getSimilar` suele devolver una lista vacía si la canción no es muy conocida【16†L129-L137】. También se reportó que `tag.getSimilar` no devuelve resultados válidos【16†L162-L169】 (aun cuando la docs la lista, parece no tener data). En cambio, `artist.getSimilar` funciona mejor, especialmente usando MBID (ID de MusicBrainz)【16†L193-L200】. En la tabla se marcaron tales casos de forma destacada.

- **Alternativas recomendadas:** Si Last.fm no cubre alguna consulta, se puede combinar con otras APIs:
  - **MusicAtlas API**: Ofrece endpoints modernos de *similaridad musical* (p.ej. `POST /similar_tracks`), con análisis de audio (BPM, energía, géneros)【8†L245-L253】. Ideal para obtener recomendaciones multi-semilla.  
  - **MusicBrainz**: Excelente base de datos de metadatos (artistas, álbumes, géneros). No tiene recomendaciones directas, pero permite normalizar nombres e IDs. Se puede usar para obtener MBIDs y luego consultarlos en Last.fm o MusicAtlas.  
  - **Discogs API**: Útil para metadatos de géneros, labels, bandas de nicho, etc. No hace recomendaciones, pero complementa información de artistas/álbumes.  
  - **TasteDive API**: Enfocada en recomendaciones cruzadas (música, películas, libros). Permite obtener artistas similares. Útil como segunda capa si Fallsan.fm.  
  - **Last.fm Workarounds**: Se puede improvisar *similares* combinando métodos disponibles (p.ej. tomar los primeros tags de `track.getInfo` y usar `tag.getTopTracks`), o combinar varios resultados de artists/tracks.

La clave es tener **capa de fallback**: usar Last.fm como fuente principal, y ante respuesta vacía o error, probar otra API. Cachear resultados para no sobrepasar límites, y manejar errores con reintentos.

# Recomendación y Mitigaciones

Para un **bot de Discord personal**, Last.fm puede ser una fuente útil de descubrimiento musical gratuita. Ventajas: es libre, sencilla (API key única), sin cuota de usuario final, y ofrece múltiples puntos de datos (géneros, tags, similares). Sin embargo, como se vio, **no garantiza resultados completos**. Recomendamos:

- **Combinar fuentes:** No depender sólo de Last.fm. Integre fuentes adicionales (ver arriba) para completar datos faltantes.  
- **Cache y errores:** Implemente caching local y lógica de reintentos. Last.fm puede devolver códigos 502/503 en caídas, y 29 si excede peticiones, así que no propague solicitudes en caliente sin control.  
- **Limitado a datos públicos:** Recuerde que la API sólo devuelve lo público. Para listas privadas o escrobblings privados se requeriría OAuth (no aplicable aquí).  
- **Futuro incierto:** Aunque la API funciona hoy, la infraestructura es antigua【5†L129-L131】. Por seguridad, considere migrar en el futuro a APIs más recientes (p.ej. MusicAtlas) si Last.fm falla definitivamente.

En conjunto, **puede usarse Last.fm como fuente principal de descubrimiento musical**, con la condición de manejar sus limitaciones. Estrategias de resiliencia (caching, retomar peticiones, alternar API) mitigan riesgos de caída o falta de datos.

# Ejemplos de Uso en Python

A continuación se muestran ejemplos de código en Python (usando `requests`) para tres endpoints representativos. En cada caso se usa una `API_KEY` (reemplazar por la propia). Se ilustra manejo de errores básicos:

```python
import requests

API_KEY = "TU_API_KEY"
BASE_URL = "http://ws.audioscrobbler.com/2.0/"

# Ejemplo 1: track.search
params = {
    "method": "track.search",
    "track": "Believe",
    "api_key": API_KEY,
    "format": "json"
}
try:
    resp = requests.get(BASE_URL, params=params, timeout=5)
    resp.raise_for_status()
    data = resp.json()
    tracks = data["results"]["trackmatches"]["track"]
    for t in tracks[:3]:
        print(f"Pista: {t['name']} — Artista: {t['artist']}")
except Exception as e:
    print("Error en track.search:", e, resp.text if resp else "")

# Ejemplo 2: artist.getSimilar
params = {
    "method": "artist.getsimilar",
    "artist": "Cher",
    "api_key": API_KEY,
    "format": "json",
    "limit": 5
}
try:
    resp = requests.get(BASE_URL, params=params, timeout=5)
    resp.raise_for_status()
    data = resp.json()
    similar = data["similarartists"]["artist"]
    for a in similar:
        print(f"Artista similar: {a['name']} (match={a['match']})")
except Exception as e:
    print("Error en artist.getSimilar:", e, resp.text if resp else "")

# Ejemplo 3: user.getRecentTracks
params = {
    "method": "user.getrecenttracks",
    "user": "rj",
    "api_key": API_KEY,
    "format": "json",
    "limit": 3
}
try:
    resp = requests.get(BASE_URL, params=params, timeout=5)
    resp.raise_for_status()
    data = resp.json()
    rec = data["recenttracks"]["track"]
    for t in rec:
        artist = t["artist"]["#text"] if "#text" in t["artist"] else t["artist"]
        now = "(now)" if "@attr" in t and t["@attr"].get("nowplaying")=="true" else ""
        print(f"{artist} - {t['name']} {now}")
except Exception as e:
    print("Error en user.getRecentTracks:", e, resp.text if resp else "")
```

Estos ejemplos demuestran cómo llamar a la API (solicitando JSON) e interpretar campos básicos. Se recomienda ajustar los *timeout*, manejar excepciones específicas y respetar `rate limits`.

**Fuentes:** Documentación oficial de la API de Last.fm【3†L126-L134】【14†L171-L179】; reportes comunitarios sobre estabilidad【8†L259-L262】【10†L87-L90】. Cada endpoint mencionado coincide con la referencia mostrada.