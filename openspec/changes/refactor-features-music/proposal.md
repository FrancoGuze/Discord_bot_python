# Change Proposal: refactor-features-music

## Why

`features/music` currently mixes UI callbacks, playback orchestration, queue rules, persistence access, and AI recommendation triggers across `cog.py`, `core/player.py`, and `ui/*`. This raises change risk and makes the player logic difficult to reason about.

Additionally, the recommendation service uses HuggingFace LLM to **invent song titles**, which leads to hallucinated tracks that YouTube resolves incorrectly. Last.fm provides **real tracks** with similarity data from actual listening patterns, making it a superior data source.

## What Changes

### Phases 1–6 (completed)
- Domain package creation and state/types extraction
- Technical separation (YouTube, presenters, message publisher, playback views/UI)
- Application use cases extraction (all 15 commands)
- AI recommendation trigger centralization
- Config/messages separation
- Slim cog.py to composition root

### Phases 7–11 (new — Last.fm recommendation engine)
- **Phase 7**: Replace `domain/spotify.py` types with `domain/lastfm.py` — LastFmTrack, LastFmArtist, AITagExtraction (AI extracts tags, not titles)
- **Phase 8**: Create `services/lastfm_service.py` — HTTP client with in-memory cache, retry with backoff, error handling per code (11=offline, 29=rate limit), and methods: get_similar_tracks, get_similar_artists, get_artist_top_tracks, get_top_tracks_by_tag, search_track
- **Phase 9**: Refactor `recommendation_service.py` — cascade flow: track.getSimilar → artist.getSimilar+getTopTracks → AI tag extraction → tag.getTopTracks → YouTube resolves audio → add to queue
- **Phase 10**: Config + env — LASTFM_API_KEY, timeouts, cache TTL, thresholds in `config.py`
- **Phase 11**: User vibe preference system — `/set_vibe` command persists user taste description (max 100 chars), appended to AI prompt for tag extraction

## Scope

In scope:
- Last.fm API integration for recommendation data source
- Cascading fallback strategy (track → artist → AI tags)
- User vibe preference storage and prompt integration
- Keep HuggingFace as AI provider for tag extraction
- Keep YouTube as audio resolver
- MusicData type stays UNCHANGED (no lastfm_id field)

Out of scope:
- User authentication with Last.fm (scrobbling, personal charts)
- MusicBrainz integration
- Alternative APIs (TasteDive, MusicAtlas)

## Rollback Plan

If Last.fm integration fails or API becomes unreliable: revert to current HuggingFace-only approach (titles → YouTube search). The cascade design means each level degrades gracefully — removing Last.fm layers just means falling through to AI tag extraction earlier.

## Affected Modules

- `features/music/domain/spotify.py` → DELETE, replaced by `domain/lastfm.py`
- `features/music/services/recommendation_service.py` → MAJOR REFACTOR
- `features/music/services/lastfm_service.py` → NEW
- `features/music/config.py` → ADD Last.fm config constants
- `features/music/cog.py` → ADD `/set_vibe` command
- `features/music/app/use_cases/set_vibe.py` → NEW (user preference persistence)
- `features/music/domain/state.py` → ADD vibe field to PlayerState (or separate per-user store)