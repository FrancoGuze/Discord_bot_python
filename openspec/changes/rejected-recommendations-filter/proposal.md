# Proposal: Rejected Recommendations Filter

## Intent

When a user deletes an AI-recommended song (`source="ai"`) from the queue, the recommendation engine has no memory of that rejection. The next generation cycle proposes the same song again because `_dedupe_candidates()` only checks against current queue contents. Users are forced to disable recommendations entirely. This change introduces a persistent rejection memory so deleted AI songs are never re-proposed.

## Scope

### In Scope
- `rejected_recommendations` SQLite table with `youtube_id`, `lastfm_mbid` (nullable), `artist`, `title`, `rejected_at`
- `RejectedRepository` following the `VibeRepository` pattern (`_ensure_table()`, `add()`, `remove()`, `is_rejected()`, `list_all()`)
- Double dedup strategy in `RecommendationService`:
  - **Pre-YouTube**: filter `LastFmTrack` candidates by `lastfm_mbid` + normalized `artist|title` against rejected list
  - **Post-YouTube**: filter `MusicData` by `youtube_id` against rejected list
- Auto-ban as side effect: `remove_multiple_from_playlist()` adds `source="ai"` songs to rejected table
- `/rejected_songs` slash command: view list + unban by selection
- `RejectedResult` enum in `domain/transport.py`

### Out of Scope
- Per-user rejection isolation (global per server)
- Expiration/TTL for rejected songs
- UI button to reject the currently playing song
- Banning user-added songs (only `source="ai"` triggers rejection)

## Capabilities

### New Capabilities
- `rejected-recommendations`: Persist rejected AI songs, filter them from recommendation cascade, view and unban via slash command

### Modified Capabilities
- `features-music`: `_dedupe_candidates()` and `_is_duplicate_music_data()` gain rejection-aware filtering; `remove_multiple_from_playlist()` gains auto-ban side effect

## Approach

New `rejected_recommendations` table (same DB). `RejectedRepository` follows the `FavouriteRepository` pattern. The ban happens as a side effect in `remove_multiple_from_playlist()` — when songs with `source="ai"` are removed, they are added to the rejected table. The recommendation service filters at two points: (1) before YouTube resolution, using `lastfm_mbid` (exact match) + normalized `artist|title` (fallback for tracks without mbid); (2) after YouTube resolution, using `youtube_id` (exact match). The `/rejected_songs` command shows a paginated list with a select to unban.

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `infrastructure/rejected_repository.py` | New | RejectedRepository with SQLite CRUD |
| `domain/transport.py` | Modified | Add `RejectedResult` enum |
| `services/recommendation_service.py` | Modified | `_dedupe_candidates()` and `_is_duplicate_music_data()` filter against rejected list |
| `core/player.py` | Modified | `remove_multiple_from_playlist()` auto-bans `source="ai"` songs |
| `ui/commands.py` | New | `rejected_songs` command handler |
| `ui/rejected_selects.py` | New | Select component for unbanning |
| `cog.py` | Modified | Register `/rejected_songs`, instantiate `RejectedRepository`, inject into services |
| `messages.py` | Modified | Add rejection-related messages |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| `lastfm_mbid` is `None` for some tracks (not all Last.fm endpoints return it) | High | Fallback to normalized `artist|title` matching when mbid is absent |
| YouTube video ID changes over time (re-uploads, different versions) | Low | Store both `youtube_id` and `lastfm_mbid`; mbid provides stable pre-YouTube dedup |
| `remove_multiple_from_playlist` needs `RejectedRepository` injected | Medium | Inject via `MusicPlayerService.__init__`, same pattern as `vibe_repo` |
| Large rejected list slows dedup queries | Low | Index on `youtube_id` and `lastfm_mbid`; list is bounded by user deletions |

## Rollback Plan

Drop `rejected_recommendations` table, remove `RejectedRepository`, revert `_dedupe_candidates()` and `_is_duplicate_music_data()` to current behavior, remove auto-ban from `remove_multiple_from_playlist()`, delete `/rejected_songs` command and associated UI. No data migration needed — the table is independent.

## Dependencies

- Existing `DB_PATH` config and `get_connection()` infrastructure
- `LastFmTrack.mbid` field (already present in domain types)
- `MusicData.id` field (youtube_id, already present)

## Success Criteria

- [ ] Deleted AI songs never reappear in future recommendation cycles
- [ ] `lastfm_mbid` is used for pre-YouTube dedup when available, falling back to `artist|title` normalization
- [ ] `youtube_id` is used for post-YouTube dedup
- [ ] Only `source="ai"` songs are banned on deletion; user-added songs are unaffected
- [ ] `/rejected_songs` shows all rejected songs with option to unban
- [ ] Rejection state persists across bot restarts (SQLite)
- [ ] Unbanned songs can be recommended again in the next cycle
