# Delta for features/music — Rejected Recommendations Filter

## ADDED Requirements

### REQ-1: Auto-reject AI songs on deletion

When `remove_multiple_from_playlist()` removes songs, it MUST check each song's `source`. Songs with `source="ai"` SHALL be added to `rejected_recommendations` via `RejectedRepository.add()`. Songs with `source="user"` SHALL NOT be added. Rejection is a side effect of removal — the removal itself MUST still succeed even if the rejection call fails.

#### SCENARIO-1a: AI song removed triggers auto-ban
- GIVEN a song with `source="ai"`, youtube_id="xyz", artist="Artist", title="Song" in `main_queue`
- WHEN `remove_multiple_from_playlist()` is called with that song's `internal_id`
- THEN the song is removed from the queue AND `RejectedRepository.add(youtube_id="xyz", artist="Artist", title="Song", ...)` is called

#### SCENARIO-1b: Mixed source removal — only AI songs banned
- GIVEN a queue with one `source="ai"` song and one `source="user"` song
- WHEN both are removed via `remove_multiple_from_playlist()`
- THEN only the AI song is added to `rejected_recommendations`; the user song is not

#### SCENARIO-1c: Rejection failure does not block removal
- GIVEN `RejectedRepository.add()` raises an exception
- WHEN `remove_multiple_from_playlist()` processes the removal
- THEN the song is still removed from queue and recommendation trigger still fires; the exception is logged

### REQ-2: No rejection for user songs

Songs with `source="user"` MUST NEVER be added to `rejected_recommendations`, regardless of removal method.

#### SCENARIO-2a: User song removed — no rejection
- GIVEN a song with `source="user"` in the queue
- WHEN removed via `remove_multiple_from_playlist()`
- THEN `RejectedRepository.add()` SHALL NOT be called for it

#### SCENARIO-2b: Only user songs removed — zero rejection calls
- GIVEN a queue with only `source="user"` songs
- WHEN `remove_multiple_from_playlist()` is called
- THEN no calls to `RejectedRepository.add()` SHALL occur

## MODIFIED Requirements

### Requirement: Deduplication against current queue

`_dedupe_candidates()` MUST filter `LastFmTrack` candidates against both the current queue AND `rejected_recommendations`. Pre-YouTube filtering uses two strategies: (1) exact `lastfm_mbid` match when available, and (2) normalized `artist|title` fallback for tracks without mbid.

(Previously: `_dedupe_candidates()` only filtered against current queue by normalized title)

#### Scenario: Deduplication against current queue
- GIVEN a candidate whose normalized title matches an existing `main_queue` song
- WHEN `_dedupe_candidates()` processes it
- THEN the candidate SHALL be excluded

#### Scenario: Rejected song blocked by mbid
- GIVEN a candidate with `mbid="mbid-456"` and a rejected song with `lastfm_mbid="mbid-456"`
- WHEN `_dedupe_candidates()` processes the candidate
- THEN it SHALL be excluded, regardless of title

#### Scenario: Rejected song blocked by artist|title (mbid is None)
- GIVEN a candidate with `mbid=None`, artist="Cher", title="Believe"
- AND a rejected song with artist="Cher", title="Believe"
- WHEN `_dedupe_candidates()` processes the candidate
- THEN it SHALL be excluded via normalized `artist|title` match

#### Scenario: Rejected mbid is NULL — no false mbid match
- GIVEN a rejected song with `lastfm_mbid=NULL`
- AND a candidate with `mbid="some-mbid"`
- WHEN `_dedupe_candidates()` compares mbids
- THEN NULL ≠ "some-mbid" — the candidate is NOT excluded by mbid; artist|title fallback applies

#### Scenario: Non-rejected candidate passes through
- GIVEN a candidate matching no rejected song by mbid or artist|title
- WHEN `_dedupe_candidates()` processes it
- THEN it SHALL pass through to YouTube resolution

### Requirement: Post-YouTube duplicate check

`_is_duplicate_music_data()` MUST also check against `rejected_recommendations` by `youtube_id`. If a resolved `MusicData` entry's `id` matches a rejected song, it SHALL be treated as a duplicate.

(Previously: `_is_duplicate_music_data()` only checked against `main_queue`)

#### Scenario: Duplicate against main queue
- GIVEN a `MusicData` with `id` or normalized title matching an existing queue song
- WHEN `_is_duplicate_music_data()` checks it
- THEN it SHALL return True

#### Scenario: Rejected song blocks by youtube_id
- GIVEN a `MusicData` with `id="abc123"` and a rejected song with `youtube_id="abc123"`
- WHEN `_is_duplicate_music_data()` checks it
- THEN it SHALL return True (blocked as rejected)

#### Scenario: Non-rejected, non-queued song passes
- GIVEN a `MusicData` whose `id` matches neither the queue nor the rejected list
- WHEN `_is_duplicate_music_data()` checks it
- THEN it SHALL return False