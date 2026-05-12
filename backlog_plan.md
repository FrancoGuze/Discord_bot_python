# Backlog plan — features.music refactor

## Goal

Reorganize `features/music` so each layer owns a clear responsibility and future changes stop accumulating inside `core/player.py` and UI callbacks.

## Refactor phases

### Phase 1 — Domain extraction
- Create `features/music/domain/`
- Move state, transport enums, and queue rules out of `types.py` and `core/player.py`
- Keep runtime behavior unchanged

### Phase 2 — Technical service split
- Extract YouTube lookup/audio-url logic into `services/youtube_service.py`
- Reduce `core/player.py` into playback-focused orchestration

### Phase 3 — Application use cases
- Introduce `features/music/app/use_cases/`
- Move command/select/button flow logic into explicit use cases

### Phase 4 — AI recommendation trigger unification
- Centralize recommendation-trigger policy
- Stop duplicating `remaining <= threshold` checks in multiple files

### Phase 5 — Playlist and config cleanup
- Split `constants.py` into message/config concerns
- Introduce playlist service and reduce direct repo access from UI

### Phase 6 — Cog slimming
- Keep `cog.py` as composition root and command registration entrypoint

## Initial implementation slice

This session starts with **Phase 1**:

1. Add `domain/` package
2. Move `PlayerState`, `MusicData`, result enums, and queue navigation logic into domain files
3. Update imports with minimum behavior change
4. Leave UI and recommendation flow behavior intact

## Risks

- Playback state synchronization (`current_song`, `current_index`, `queue`) is fragile
- `play_next` / `play_prev` rely on async stop callbacks and can regress if queue rules change
- Recommendation triggers currently depend on queue math spread across files

## Done criteria for Phase 1

- `features/music/core/player.py` no longer owns pure queue navigation rules
- Domain state/rules live outside UI and Discord transport concerns
- Imports compile without changing external command behavior
