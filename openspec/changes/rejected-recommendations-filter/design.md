# Design: Rejected Recommendations Filter

## Technical Approach

New `rejected_recommendations` table + `RejectedRepository` (mirrors `FavouriteRepository` pattern). Auto-ban for `source="ai"` songs in `remove_multiple_from_playlist()`. Dual dedup in `RecommendationService`: pre-YouTube by mbid/artist|title, post-YouTube by youtube_id. `/rejected_songs` slash command with Select for unbanning.

## Architecture Decisions

| Decision | Chosen | Rejected | Rationale |
|----------|--------|----------|-----------|
| Dedup lookup | Batch `get_all_rejected_keys()` at generation start | Per-candidate `is_rejected()` queries | 1 query vs N+1 per cascade level |
| Normalization | Extract `_normalize_title` → `infrastructure/utils.py` | Duplicate in `RejectedRepository` | Both services need identical normalization |
| Auto-ban failure | try/except logs error; removal continues | Fail the removal | REQ-1c: rejection failure MUST NOT block removal |
| Rejected keys scope | `self._rejected_keys` instance var during generation | Pass as param through 8 cascade methods | Minimal signature changes |

## Data Flow

```
User removes AI song
  → remove_multiple_from_playlist()
    ├─ removes from queue (always)
    ├─ if source="ai": rejected_repo.add(youtube_id, artist, title, mbid=None)
    └─ triggers ensure_recommendations()

Recommendation cycle:
  → get_all_rejected_keys()  ← batch pre-load (1 query)
  → [Level 1/2/2b/3 cascades]
  → _dedupe_candidates()     ← adds: mbid match, artist|title match
  → _resolve_on_youtube()
  → _is_duplicate_music_data() ← adds: youtube_id match
  → add_to_playlist(source="ai")
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `infrastructure/rejected_repository.py` | Create | RejectedRepository with SQLite CRUD |
| `infrastructure/utils.py` | Create | `normalize_title()` extracted from RecommendationService |
| `domain/transport.py` | Modify | Add `RejectedResult` enum |
| `services/recommendation_service.py` | Modify | Inject `rejected_repo`; batch-load keys; extend dedup |
| `core/player.py` | Modify | Inject `rejected_repo`; auto-ban AI songs in removal |
| `ui/rejected_selects.py` | Create | `RejectedRemoveSelect` (discord.ui.Select) |
| `ui/commands.py` | Modify | Add `rejected_songs()` handler |
| `app/use_cases/prepare_unban_rejected.py` | Create | Use case: fetch rejected list for Select |
| `cog.py` | Modify | Instantiate + inject `RejectedRepository`, register command |
| `messages.py` | Modify | Add `MSG_REJECTED_*` strings |

## Interfaces

### RejectedRepository (new)
```python
class RejectedRepository:
    def __init__(self): ...          # calls _ensure_table()
    def add(self, youtube_id: str, artist: str, title: str,
            lastfm_mbid: str | None = None) -> bool: ...  # INSERT OR IGNORE
    def remove(self, youtube_id: str) -> bool: ...         # DELETE, returns affected
    def list_all(self) -> list[dict]: ...                  # ORDER BY rejected_at DESC
    def get_all_rejected_keys(self) -> dict: ...           # {"youtube_ids": set, "mbids": set, "artist_title_pairs": set}
```

Table: `rejected_recommendations (id PK, youtube_id TEXT UNIQUE, lastfm_mbid TEXT nullable, artist TEXT, title TEXT, rejected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)`. Indexes on `youtube_id`.

### RecommendationService — key changes

`__init__` accepts `rejected_repo: RejectedRepository | None`. In `_generate_and_add_recommendations()`: batch-load `self._rejected_keys` at start, clear in finally. In `_dedupe_candidates()`: skip if `track["mbid"] in rejected_keys["mbids"]` (NULL excluded) or `normalize(artist)|normalize(title) in rejected_keys["artist_title_pairs"]`. In `_is_duplicate_music_data()`: return True if `music_data["id"] in rejected_keys["youtube_ids"]`. All gated by `if self._rejected_keys:`.

`_normalize_title()` extracted to `infrastructure.utils.normalize_title()`. Both `RecommendationService` and `RejectedRepository` import from there.

### MusicPlayerService — key change

`__init__` accepts `rejected_repo: RejectedRepository | None`. In `remove_multiple_from_playlist()`, after identifying `removed_songs` (still inside lock): iterate removed, for `source="ai"` songs call `self.rejected_repo.add(song["id"], song["uploader"], song["title"], lastfm_mbid=None)` wrapped in try/except. MusicData has no mbid field, so we pass None.

### Slash command + UI

`/rejected_songs` → `rejected_songs()` handler in `commands.py`. Uses `PrepareUnbanRejectedUseCase` to fetch list, displays embed with `RejectedRemoveSelect` (patterned after `FavouriteRemoveSelect`). Select callback calls `cog.rejected_repo.remove(youtube_id)` and updates embed with confirmation.

## Edge Cases

| Edge Case | Handling |
|-----------|----------|
| `lastfm_mbid` is NULL in rejected table | SQL `= NULL` → false; `get_all_rejected_keys()` excludes NULL from mbids set |
| `RejectedRepository.add()` raises | try/except logs; removal continues; song not persisted (may reappear) |
| Empty rejected list | `list_all()` → `[]`; command shows `MSG_REJECTED_EMPTY` |
| `rejected_repo` is None (optional injection) | All rejection logic gated by `if self.rejected_repo:` |

## Migration

`_ensure_table()` in constructor — same pattern as `FavouriteRepository`. No script needed. Rollback: `DROP TABLE rejected_recommendations`.

## Testing Strategy

| Layer | What | How |
|-------|------|-----|
| Repository | CRUD, idempotency, NULL mbid | SQLite in-memory |
| Service | Dedup filters by mbid/artist|title/youtube_id | Mock `RejectedRepository`, inject `_rejected_keys` |
| Core | Auto-ban for AI songs, ignore user songs, survive failure | Mock `RejectedRepository`, assert calls |
| Integration | Full reject→dedup→unban→pass cycle | SQLite in-memory, mock Last.fm/YouTube |
