# Tasks: Rejected Recommendations Filter

## Phase A: Foundation

- [x] **A1** Create `infrastructure/rejected_repository.py`: `RejectedRepository` with `_ensure_table`, `add`, `remove`, `is_rejected`, `list_all`, `get_all_rejected_keys`. Pattern: `FavouriteRepository`. Deps: none. AC: SCENARIO-1a through 1f pass.
- [x] **A2** Create `infrastructure/utils.py`: extract `normalize_title()` from `RecommendationService`; update service to import it. Deps: none. AC: identical normalization behavior.
- [x] **A3** Add `RejectedResult` enum to `domain/transport.py`. Deps: none. AC: enum is importable.
- [x] **A4** Add `MSG_REJECTED_*` strings to `messages.py`. Deps: none. AC: all new messages defined.

## Phase B: Service Layer

- [x] **B1** Modify `services/recommendation_service.py`: inject optional `rejected_repo`; batch-load `self._rejected_keys` at generation start (clear in `finally`); extend `_dedupe_candidates()` to filter by `mbid` + normalized `artist|title`; extend `_is_duplicate_music_data()` to filter by `youtube_id`. Deps: A1, A2. AC: rejected songs blocked pre/post-YouTube; non-rejected pass through.

## Phase C: Core Layer

- [x] **C1** Modify `core/player.py`: inject optional `rejected_repo` into `MusicPlayerService.__init__`; in `remove_multiple_from_playlist()`, auto-ban `source="ai"` songs via `rejected_repo.add()` wrapped in try/except (log error, never block removal). Deps: A1. AC: SCENARIO-1a, 1b, 1c, 2a, 2b pass.

## Phase D: UI Layer

- [x] **D1** Create `app/use_cases/prepare_unban_rejected.py`: use case returning rejected list ordered by `rejected_at DESC`. Pattern: `PrepareRemoveFavouriteUseCase`. Deps: A1. AC: returns empty or populated result.
- [x] **D2** Create `ui/rejected_selects.py`: `RejectedRemoveSelect` (discord.ui.Select) that calls `cog.rejected_repo.remove(youtube_id)` and updates embed with confirmation. Pattern: `FavouriteRemoveSelect`. Deps: A1, D1. AC: SCENARIO-2c passes.
- [x] **D3** Add `rejected_songs()` handler to `ui/commands.py`: defer, call use case, show embed + `RejectedRemoveSelect` (or empty message). Deps: D1, D2, A4. AC: SCENARIO-2a, 2b pass.

## Phase E: Composition

- [x] **E1** Modify `cog.py`: instantiate `RejectedRepository`, inject into `MusicPlayerService`, register `/rejected_songs` command. Deps: A1, B1, C1, D3. AC: bot starts, command registers, full reject→dedup→unban→pass cycle works.
