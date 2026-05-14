# Tasks: refactor-features-music

## Phase 1 — Domain extraction

- [x] 1.1 Create `features/music/domain/` package and split state/types/result enums into dedicated modules
- [x] 1.2 Extract queue rebuild and navigation rules from `core/player.py` into domain code
- [x] 1.3 Update imports and keep external behavior unchanged
- [x] 1.4 Verify affected files still align with the phase-1 spec delta

## Phase 2 — Technical separation

- [x] 2.1 Extract YouTube technical logic into `features/music/services/youtube_service.py`
- [x] 2.2 Extract player embed rendering into `features/music/ui/presenters.py`
- [x] 2.3 Extract player message publishing into `features/music/ui/message_publisher.py`
- [x] 2.4 Extract end-queue view factory into `features/music/ui/playback_views.py`
- [x] 2.5 Extract player view factory into `features/music/ui/playback_ui.py`

## Phase 3 — Application use cases

### 3a: Simple state toggles

- [x] 3.1 Extract `start_playback` → `features/music/app/use_cases/start_playback.py`
- [x] 3.2 Extract `skip_song` → `features/music/app/use_cases/skip_song.py`
- [x] 3.3 Extract `prev_song` → `features/music/app/use_cases/prev_song.py`
- [x] 3.4 Extract `alternate_song` → `features/music/app/use_cases/alternate_song.py`
- [x] 3.5 Extract `alternate_loop` → `features/music/app/use_cases/alternate_loop.py`
- [x] 3.6 Extract `alternate_shuffle` → `features/music/app/use_cases/alternate_shuffle.py`; `ui/commands.py` delegates shuffle toggle + rebuild

### 3b: Read-only queries

- [x] 3.7 Extract `see_playlist` → `features/music/app/use_cases/see_playlist.py`; returns formatted queue or empty flag
- [x] 3.8 Extract `playlist_list` → `features/music/app/use_cases/playlist_list.py`; returns formatted list or empty flag

### 3c: Disconnect and cleanup

- [x] 3.9 Extract `remove_bot_from_vc` → `features/music/app/use_cases/disconnect.py`; disconnects VC + resets all state fields

### 3d: Playlist persistence

- [x] 3.10 Extract `playlist_save` → `features/music/app/use_cases/playlist_save.py`; validates + saves via repo + updates in-memory list
- [x] 3.11 Extract `playlist_load` → `features/music/app/use_cases/playlist_load.py`; loads via repo + merges into state, returns metadata for recommender policy (NO direct AI trigger)
- [x] 3.12 Extract `playlist_delete` → `features/music/app/use_cases/playlist_delete.py`; deletes via repo + updates in-memory list

### 3e: Search and removal (view-based)

- [x] 3.13 Extract `search_and_add` search logic → `features/music/app/use_cases/search_and_add.py`; returns search results or no-results flag (view stays in UI)
- [x] 3.14 Extract `remove_song` preparation → `features/music/app/use_cases/prepare_remove_song.py`; returns queue copy for view (view stays in UI)

### 3f: Infrastructure

- [x] 3.15 Extract `db_init` → `features/music/app/use_cases/db_init.py`; calls repo.tables_creation()

### 3g: Cleanup

- [x] 3.16 Update `ui/commands.py` to import all new use cases from `__init__.py`
- [x] 3.17 Remove orphaned business logic from `ui/commands.py` (verify all commands only delegate + respond)
- [x] 3.18 Move AI recommendation trigger from `commands.playlist_load` to `cog.py` as orchestrator policy (temporarily, pending Phase 4)

## Phase 4 — Centralize AI recommendation trigger policy

- [x] 4.1 Remove `remaining <= 3` and `generate_ai_recommendations` pre-check from `core/player.py:add_to_playlist`; call `ensure_recommendations()` unconditionally after adding
- [x] 4.2 Remove `remaining <= 3` and `generate_ai_recommendations` pre-check from `core/player.py:remove_from_playlist`; call `ensure_recommendations()` unconditionally after removing
- [x] 4.3 Remove `remaining <= 3` and `generate_ai_recommendations` pre-check from `core/player.py:_after_play`; call `ensure_recommendations()` unconditionally after advancing
- [x] 4.4 Simplify `cog.py:load_playlist` — call `ensure_recommendations()` on success instead of checking `should_trigger_recommendations`; simplified `PlaylistLoadResult` to just success+message
- [x] 4.5 Simplify `ui/buttons.py:AIRecommendationsButton` — already calls `ensure_recommendations()` with no args (defaults handle remaining check); comment updated for clarity
- [x] 4.6 Verify `RecommendationService.ensure_recommendations()` already performs all validations internally (flag, cooldown, remaining, is_generating) — confirmed no regressions

## Phase 5 — Config/messages separation and repo access cleanup

- [x] 5.1 Create `features/music/messages.py` with all `MSG_*` constants from `constants.py`
- [x] 5.2 Create `features/music/config.py` with `DB_PATH` (and any future thresholds/paths)
- [x] 5.3 Update all use case imports (`from ...constants import MSG_*` → `from ...messages import MSG_*`)
- [x] 5.4 Update `ui/commands.py` import (`from ..constants import` → `from ..messages import`)
- [x] 5.5 Update `infrastructure/repositories.py` import (`from features.music.constants import DB_PATH` → `from features.music.config import DB_PATH`)
- [x] 5.6 Convert `constants.py` into a compatibility shim that re-exports from `messages.py` and `config.py`
- [x] 5.7 Verify no imports from `constants.py` remain outside the shim (all consumers use `messages` or `config` directly)

## Phase 6 — Slim cog.py to composition root

- [x] 6.1 Move `validate_and_respond` to `app/validators.py` as a standalone async function; use cases call it directly instead of through `cog`
- [x] 6.2 Move AI recommendation trigger from `cog.py:load_playlist` back to `ui/commands.py:playlist_load` (the command handler is the orchestrator, not the cog)
- [x] 6.3 Slim `cog.py` validator wrappers — removed `is_user_in_vc`, `is_bot_in_vc`, `validate_interaction`, `validate_and_respond` method wrappers from cog; all consumers import directly from `app/validators`
- [x] 6.4 Verify `cog.py` only wires services, delegates commands, and initializes state — no business logic remains

## Phase 7 — Last.fm domain types

- [x] 7.1 Create `features/music/domain/lastfm.py` with `LastFmTrack`, `LastFmArtist`, `AITagExtraction` TypedDicts
- [x] 7.2 Delete `features/music/domain/spotify.py` (AudioFeatures, SpotifyTrack, AIRecommendationParams are obsolete)
- [x] 7.3 Verify no imports reference `domain.spotify` anywhere in the codebase

## Phase 8 — Last.fm service client

- [x] 8.1 Create `features/music/services/lastfm_service.py` with `LastFmService` class
- [x] 8.2 Implement `get_similar_tracks(artist, track, limit)` — calls `track.getSimilar`, returns list of `LastFmTrack`
- [x] 8.3 Implement `get_similar_artists(artist, limit)` — calls `artist.getSimilar`, returns list of `LastFmArtist`
- [x] 8.4 Implement `get_artist_top_tracks(artist, limit)` — calls `artist.getTopTracks`, returns list of `LastFmTrack`
- [x] 8.5 Implement `get_top_tracks_by_tag(tag, limit)` — calls `tag.getTopTracks`, returns list of `LastFmTrack`
- [x] 8.6 Implement `search_track(query, limit)` — calls `track.search`, returns list of `LastFmTrack`
- [x] 8.7 Add in-memory cache with TTL per method (default 5 min), keyed by method+params
- [x] 8.8 Add retry with exponential backoff for 5xx and error code 11 (service offline)
- [x] 8.9 Add rate-limit handling for error code 29 (no immediate retry, return empty)
- [x] 8.10 Add configurable timeout per request (default 5s)
- [x] 8.11 Add logging for all API calls, errors, and cache hits/misses

## Phase 9 — Cascade recommendation flow

- [x] 9.1 Refactor `_generate_and_add_recommendations` to implement Level 1: iterate seed songs → `lastfm_service.get_similar_tracks` → collect results ranked by match score
- [x] 9.2 Implement Level 2: if Level 1 yields insufficient results → extract unique artists from seeds → `get_similar_artists` → `get_artist_top_tracks` → aggregate
- [x] 9.3 Implement Level 3: if Levels 1–2 insufficient → HuggingFace extracts genre/mood tags from seed titles → `get_top_tracks_by_tag` per tag
- [x] 9.4 Refactor `_call_ai_for_recommendations` → rename to `_extract_tags_with_ai(seed_titles, vibe)` returning `AITagExtraction`
- [x] 9.5 Update AI prompt: ask for genre/mood tags instead of song titles; accept optional vibe string appended to prompt
- [x] 9.6 Implement `LastFmTrack` → search string builder (`"{artist} - {title}"`) for YouTube resolution
- [x] 9.7 Update `_search_and_build_music_data` to accept a structured search query instead of raw AI title
- [x] 9.8 Update deduplication to normalize "Artist - Title" format for comparison against queue
- [x] 9.9 Remove old HuggingFace-only song title generation flow (parse, normalize, search-by-title)
- [x] 9.10 Wire `LastFmService` instance in `cog.py` and inject into `RecommendationService`

## Phase 10 — Configuration and environment

- [x] 10.1 Add Last.fm constants to `config.py`: `LASTFM_API_KEY`, `LASTFM_BASE_URL`, `LASTFM_REQUEST_TIMEOUT`, `LASTFM_MAX_RETRIES`, `LASTFM_RETRY_BACKOFF`, `LASTFM_CACHE_TTL`
- [x] 10.2 Add HuggingFace constants to `config.py`: `HF_API_KEY`, `HF_MODEL`, `HF_TIMEOUT`, `HF_MAX_RETRIES` (move from RecommendationService hardcoded values)
- [x] 10.3 Add recommendation threshold constants to `config.py`: `REC_MIN_USER_SONGS`, `REC_REMAINING_THRESHOLD`, `REC_COOLDOWN_SECONDS`, `REC_DEFAULT_COUNT`
- [x] 10.4 Update `RecommendationService.__init__` to read all config from `config.py` instead of hardcoded defaults
- [x] 10.5 Update `LastFmService.__init__` to read all config from `config.py`
- [x] 10.6 Add `LASTFM_API_KEY` to `.env.example` with placeholder

## Phase 11 — User vibe preference system

- [x] 11.1 Add `user_vibes` dict to `PlayerState` + `VibeRepository` in SQLite for per-user persistence
- [x] 11.2 Create `features/music/app/use_cases/set_vibe.py` — validates vibe string (max 100 chars), stores per user
- [x] 11.3 Create `features/music/app/use_cases/get_vibe.py` + `clear_vibe.py` — retrieves/clears user's vibe
- [x] 11.4 Add `/set_vibe`, `/clear_vibe`, `/get_vibe` commands to `cog.py`
- [x] 11.5 Add vibe retrieval in `RecommendationService.ensure_recommendations` — `user_id` param + `_resolve_vibe()` method
- [x] 11.6 Add `MSG_VIBE_SET`, `MSG_VIBE_CLEARED`, `MSG_VIBE_CURRENT`, `MSG_VIBE_NOT_SET`, `MSG_VIBE_TOO_LONG` to `messages.py`
- [x] 11.7 Update AI prompt in `_extract_tags_with_ai` to append vibe when available