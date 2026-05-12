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