# Specification Delta: features.music refactor — Complete

## Phase 1 — Domain extraction

### Requirement: Music domain state ownership
The music feature MUST store player state and transport result types in dedicated domain modules instead of a mixed utility file.

#### Scenario: Domain state is imported by playback orchestration
- **Given** the music playback code needs `PlayerState`
- **When** the playback layer imports state definitions
- **Then** it SHALL import them from the domain package
- **And** the behavior of the runtime state SHALL remain unchanged

#### Scenario: Queue navigation domain rules
- **Given** the playback layer advances or rewinds the queue
- **When** it evaluates the next current song
- **Then** the navigation logic SHALL be resolved by a domain-level helper or service
- **And** loop behavior SHALL remain unchanged

---

## Phase 3 — Application use cases

### Requirement: Application use case pattern for music commands
Each music command that contains business logic or state mutation MUST be extracted from `ui/commands.py` into a dedicated use case class under `features/music/app/use_cases/`. Use cases SHALL encapsulate validation, business rule execution, and result mapping. They SHALL NOT import Discord view classes or construct Discord UI components directly.

#### Scenario: Command delegates to use case and sends response
- **Given** a music command in `ui/commands.py` that mutates state or enforces rules
- **When** the command handler receives an interaction
- **Then** it SHALL instantiate the corresponding use case, call `execute()`, and use the returned result to send the Discord response
- **And** the command handler SHALL NOT contain business logic beyond response formatting

---

## Phase 4 — Centralize AI recommendation trigger policy

### Requirement: Centralized recommendation trigger policy
AI recommendation triggers MUST be invoked from a single orchestration point rather than scattered across `core/player.py`, `ui/buttons.py`, and `cog.py`. All callers SHALL delegate to `RecommendationService.ensure_recommendations()` without pre-checking thresholds, since the service already validates flags, cooldowns, and remaining thresholds internally.

#### Scenario: Player adds a song and triggers recommendations
- **Given** a song is added to the playlist via `add_to_playlist`
- **When** the addition completes
- **Then** `MusicPlayerService` SHALL call `self.recommendation_service.ensure_recommendations()` without pre-checking thresholds

#### Scenario: No duplicate threshold checks before ensure_recommendations
- **Given** any component that needs to trigger recommendations
- **When** it calls `ensure_recommendations()`
- **Then** it SHALL pass the desired parameters and let the service decide whether to generate
- **And** it SHALL NOT compute `remaining` or check `generate_ai_recommendations` beforehand

---

## Phase 5 — Config/messages separation

### Requirement: Separate user-facing messages from infrastructure configuration
The `constants.py` module MUST be split into two dedicated modules: `messages.py` for user-facing Discord strings and `config.py` for infrastructure paths and thresholds.

#### Scenario: Use cases import messages from the messages module
- **Given** a use case that returns user-facing text
- **When** it imports a `MSG_*` constant
- **Then** it SHALL import from `features/music/messages.py`

#### Scenario: Infrastructure imports config from the config module
- **Given** repository code that needs `DB_PATH`
- **When** it imports the database path
- **Then** it SHALL import from `features/music/config.py`

---

## Phase 6 — Slim cog to composition root

### Requirement: Cog as composition root only
`cog.py` MUST act exclusively as a composition root — wiring services, use cases, and Discord command registration. It SHALL NOT contain business logic, state mutation beyond initialization, or direct orchestration of use case results.

#### Scenario: Cog initializes services and state
- **Given** the Music cog is loaded
- **When** `__init__` runs
- **Then** it SHALL create `PlayerState`, `MusicPlayerService`, and `PlaylistRepository` instances
- **And** it SHALL NOT perform any business logic beyond initialization

#### Scenario: Cog command handlers delegate without orchestration
- **Given** a Discord command is invoked by a user
- **When** the command handler in `cog.py` receives the interaction
- **Then** it SHALL delegate to `ui/commands.py` with a single line
- **And** it SHALL NOT contain conditional branching beyond result routing

### Requirement: Validators belong to the application layer
Validation functions (`is_user_in_vc`, `is_bot_in_vc`, `validate_interaction`, `validate_and_respond`) are application-layer concerns and MUST be accessible from use cases without going through the cog.

#### Scenario: Use cases call validators directly
- **Given** a use case needs to validate user/bot voice channel state
- **When** it calls a validator
- **Then** it SHALL import from `app/validators` directly
- **And** it SHALL NOT call `cog.validate_and_respond()` as an indirection layer

### Requirement: Recommendation orchestration moves from cog to commands layer
The AI recommendation trigger logic in `cog.load_playlist` belongs in the UI commands layer alongside the use case invocation, not in the composition root.

#### Scenario: Load playlist command handles recommendation trigger
- **Given** a playlist is loaded via the `load_playlist` command
- **When** the use case returns success
- **Then** the command handler in `ui/commands.py` SHALL trigger `ensure_recommendations()`
- **And** `cog.py` SHALL NOT contain recommendation orchestration logic

---

## Phase 7 — Last.fm domain types

### Requirement: Replace Spotify domain types with Last.fm domain types
The `domain/spotify.py` module MUST be replaced by `domain/lastfm.py` containing types that model Last.fm API responses and AI tag extraction output. Spotify-specific types (AudioFeatures, SpotifyTrack, AIRecommendationParams) are NO LONGER needed.

#### Scenario: Recommendation service imports Last.fm track type
- **Given** the recommendation service needs to represent a track returned by Last.fm
- **When** it imports a track type
- **Then** it SHALL import `LastFmTrack` from `features.music.domain.lastfm`
- **And** `LastFmTrack` SHALL contain `title`, `artist`, `match`, `mbid`, `url`, and `source` fields

#### Scenario: AI extracts tags instead of song titles
- **Given** the recommendation cascades to AI tag extraction
- **When** the AI model processes user seed songs
- **Then** it SHALL output an `AITagExtraction` with `tags` (list of genre strings) and optional `mood`
- **And** it SHALL NOT output song titles

---

## Phase 8 — Last.fm service client

### Requirement: Last.fm HTTP client with resilience patterns
A new `services/lastfm_service.py` MUST encapsulate all Last.fm API communication. It SHALL implement in-memory caching with TTL, retry with exponential backoff for transient errors (5xx, code 11), and graceful handling of rate limits (code 29).

#### Scenario: Similar tracks retrieved successfully
- **Given** a seed track with artist and title
- **When** `get_similar_tracks(artist, track)` is called
- **Then** the service SHALL call `track.getSimilar` and return a list of `LastFmTrack`
- **And** each track SHALL include the `match` score from Last.fm

#### Scenario: Similar tracks returns empty
- **Given** a seed track that is not well-known
- **When** `get_similar_tracks` returns an empty list
- **Then** the service SHALL return an empty list (not an error)
- **And** the caller SHALL cascade to the next fallback level

#### Scenario: Last.fm returns 5xx or service-offline error
- **Given** Last.fm is temporarily unavailable
- **When** the HTTP response is 5xx or error code 11
- **Then** the service SHALL retry up to `max_retries` times with exponential backoff
- **And** if all retries fail, it SHALL return an empty list and log the error

#### Scenario: Last.fm returns rate-limit error
- **Given** the API key has exceeded its request rate
- **When** Last.fm returns error code 29
- **Then** the service SHALL NOT retry immediately
- **And** it SHALL return an empty list and log a rate-limit warning

#### Scenario: Cached result avoids redundant API calls
- **Given** a recent call to `get_similar_tracks("Cher", "Believe")` within the cache TTL
- **When** the same call is made again
- **Then** the service SHALL return the cached result without making an HTTP request

---

## Phase 9 — Cascade recommendation flow

### Requirement: Cascading Last.fm → AI tags → YouTube recommendation engine
The `recommendation_service.py` MUST implement a four-level cascade for generating song recommendations:

1. **Level 1**: For each seed song, call `track.getSimilar` → collect similar tracks
2. **Level 2**: If Level 1 yields insufficient results, call `artist.getSimilar` + `artist.getTopTracks` for each seed artist
3. **Level 3**: If Levels 1–2 yield insufficient results, call AI to extract genre/mood tags from seed song titles → call `tag.getTopTracks` for each tag
4. **Resolve**: For each recommended track, search YouTube for audio → build MusicData with `source="ai"`

#### Scenario: Level 1 returns enough similar tracks
- **Given** the user's seed songs produce similar tracks from `track.getSimilar`
- **When** at least `count` non-duplicate tracks are collected
- **Then** the service SHALL skip Levels 2–3 and proceed to YouTube resolution

#### Scenario: Level 1 returns empty, Level 2 fills the gap
- **Given** seed songs are not well-known (e.g., niche artist)
- **When** `track.getSimilar` returns empty for multiple seeds
- **Then** the service SHALL call `artist.getSimilar` and `artist.getTopTracks`
- **And** aggregate results ranked by `match` score

#### Scenario: Levels 1–2 return insufficient results, Level 3 fills the gap
- **Given** both track and artist similarity yield few results
- **When** the total unique non-duplicate tracks are below the requested count
- **Then** HuggingFace SHALL extract genre/mood tags from seed song titles
- **And** `tag.getTopTracks` SHALL be called for each extracted tag

#### Scenario: Deduplication against current queue
- **Given** a set of candidate recommended tracks from any level
- **When** a track's normalized title matches an existing track in `main_queue`
- **Then** that candidate SHALL be excluded

#### Scenario: YouTube resolves audio for each recommended track
- **Given** a deduplicated list of Last.fm recommended tracks
- **When** each track is searched on YouTube as "Artist - Title"
- **Then** if a match is found, a MusicData entry with `source="ai"` SHALL be created
- **And** if no match is found, that track SHALL be skipped silently

---

## Phase 10 — Configuration and environment

### Requirement: Centralized Last.fm configuration
All Last.fm configuration (API key, base URL, timeouts, cache TTL, retry settings) MUST live in `features/music/config.py`. The API key MUST be read from the `LASTFM_API_KEY` environment variable. HuggingFace configuration SHALL also be centralized here.

#### Scenario: Last.fm API key from environment
- **Given** the `LASTFM_API_KEY` environment variable is set
- **When** `lastfm_service` initializes
- **Then** it SHALL read the key from `config.LASTFM_API_KEY`
- **And** it SHALL NOT hardcode the key

#### Scenario: Missing API key produces clear error
- **Given** `LASTFM_API_KEY` is not set in the environment
- **When** `lastfm_service` attempts an API call
- **Then** it SHALL log a clear error message and return empty results (not crash)

---

## Phase 11 — User vibe preference system

### Requirement: User vibe preference for AI tag extraction
Users MUST be able to set a personal vibe description (max 100 characters) that gets appended to the AI prompt when extracting genre/mood tags. This SHAlL be stored per-user and persist across sessions.

#### Scenario: User sets their vibe
- **Given** a user invokes `/set_vibe`
- **When** they provide a description like "rock alternativo de los 90s, algo melancólico"
- **Then** the vibe SHALL be stored for that user ID
- **And** truncated to 100 characters maximum
- **And** the user SHALL receive a confirmation message

#### Scenario: AI tag extraction includes user vibe
- **Given** a user has set a vibe and their songs trigger Level 3 tag extraction
- **When** HuggingFace processes the seed songs
- **Then** the prompt SHALL include the user's vibe appended as context
- **And** the AI SHALL produce tags influenced by that vibe

#### Scenario: User with no vibe uses default behavior
- **Given** a user has NOT set a vibe
- **When** Level 3 tag extraction triggers
- **Then** the AI prompt SHALL proceed with only the seed song titles as context