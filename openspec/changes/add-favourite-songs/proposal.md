# Proposal: Add Favourite Songs

## Intent

Allow users to mark the current song as a favourite from the player embed, and load all favourites as a playlist. This provides a quick way to save and replay songs without creating a named playlist.

## Scope

### In Scope
- `favourites` table in SQLite with `user_id`, `youtube_id`, `title`, `url`, `uploader`, `view_count`, `created_at`; UNIQUE constraint on `(user_id, youtube_id)`
- `FavouriteRepository` with `add_favourite()`, `remove_favourite()`, `is_favourited()`, `list_favourites()`
- `FavouriteResult` enum in domain/transport
- `ToggleFavouriteUseCase` (add if absent, remove if present)
- `LoadFavouritesUseCase` (load favourites as `list[MusicData]`)
- `FavouriteButton` in PlayerView (toggle: filled ❤️ / outline 🤍)
- `/cargar_favoritos` slash command to load favourites into the queue
- Favourite indicator in player embed
- Messages for favourite feedback

### Out of Scope
- Per-user isolation in a multi-server scenario (global favourites per server for now)
- UI to browse or remove individual favourites from a list
- Syncing favourites across servers

## Capabilities

### New Capabilities
- `favourites`: Add/remove songs to a favourites list, load favourites as a playlist, display favourite status in the player embed

### Modified Capabilities
- `features-music`: PlayerView gains a new button; presenter displays favourite indicator

## Approach

New `favourites` table (same DB as playlists). `FavouriteRepository` follows the `VibeRepository` pattern (`_ensure_table()`, CRUD methods). `ToggleFavouriteUseCase` uses `is_favourited()` to decide add vs remove. `FavouriteButton` uses `interaction.user.id` to identify the user. Since the server is personal, all users share favourites (no user_id filtering on load — we store user_id for future per-user support but load all).

## Affected Areas

| Area | Impact | Description |
|------|--------|-------------|
| `infrastructure/favourite_repository.py` | New | FavouriteRepository with SQLite CRUD |
| `infrastructure/repositories.py` | Modified | Ensure `favourites` table creation on init |
| `domain/transport.py` | Modified | Add `FavouriteResult` enum |
| `app/use_cases/toggle_favourite.py` | New | Toggle add/remove logic |
| `app/use_cases/load_favourites.py` | New | Load favourites as MusicData list |
| `app/use_cases/__init__.py` | Modified | Export new use cases |
| `ui/buttons.py` | Modified | Add `FavouriteButton` |
| `ui/views.py` | Modified | Add `FavouriteButton` to PlayerView Row 2 |
| `ui/commands.py` | New | `cargar_favoritos` command handler |
| `ui/presenters.py` | Modified | Show favourite indicator in embed |
| `cog.py` | Modified | Register slash command + instantiate FavouriteRepository |
| `messages.py` | Modified | Add favourite messages |

## Risks

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| PlayerView rows | None | No explicit `row` assignment — let Discord auto-arrange. Buttons fill rows of 5 naturally |
| `is_favourited()` called on every embed render — DB hit per render | Medium | Cache favourited song IDs in PlayerState; invalidate on toggle |
| YouTube URL may change over time — favourites could break | Low | Store `youtube_id` (stable) alongside `url` (volatile); reconstruct URL if needed |

## Rollback Plan

Remove `favourites` table, `FavouriteRepository`, `FavouriteButton`, `/cargar_favoritos` command, and all use cases. Revert PlayerView and presenter to current state. No data migration needed — the table is independent.

## Dependencies

- Existing `DB_PATH` config and `get_connection()` infrastructure
- `MusicData` TypedDict schema

## Success Criteria

- [ ] User can toggle favourite on current song via ❤️ button in PlayerView
- [ ] Button shows filled ❤️ when song is favourited, outline when not
- [ ] `/cargar_favoritos` loads all favourite songs into the queue
- [ ] Favourite state persists across bot restarts (SQLite)
- [ ] No duplicate entries (UNIQUE constraint works)
- [ ] Player embed shows indicator when current song is a favourite