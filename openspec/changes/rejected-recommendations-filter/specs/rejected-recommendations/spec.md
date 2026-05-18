# Rejected Recommendations Specification

## Purpose

Persistent memory of rejected AI-recommended songs, preventing re-proposal and allowing users to view and unban them.

## Requirements

### REQ-1: RejectedRepository CRUD

The system SHALL provide a `RejectedRepository` backed by a `rejected_recommendations` SQLite table with columns: `youtube_id` (TEXT, UNIQUE), `lastfm_mbid` (TEXT, nullable), `artist` (TEXT), `title` (TEXT), `rejected_at` (TIMESTAMP default CURRENT_TIMESTAMP). The repository MUST follow the `FavouriteRepository`/`VibeRepository` pattern.

| Method | Behavior |
|--------|----------|
| `_ensure_table()` | Create table if absent (idempotent) |
| `add(youtube_id, artist, title, lastfm_mbid=None)` | INSERT OR IGNORE; `rejected_at` defaults to now |
| `remove(youtube_id)` | DELETE by youtube_id; return True if deleted |
| `is_rejected(youtube_id)` | Return True if exact youtube_id match exists |
| `is_rejected(lastfm_mbid)` | Return True if exact mbid match exists; NULL mbids SHALL NOT match |
| `is_rejected(artist, title)` | Return True if normalized artist\|title matches |
| `list_all()` | Return all records ordered by `rejected_at` DESC |
| `get_all_rejected_keys()` | Return sets of youtube_ids, non-null mbids, and normalized artist\|title pairs |

#### SCENARIO-1a: Add with full fields
- GIVEN an AI song with youtube_id, artist, title, lastfm_mbid
- WHEN `add()` is called
- THEN record is inserted with all fields and `rejected_at=CURRENT_TIMESTAMP`

#### SCENARIO-1b: Add without mbid
- GIVEN a song with lastfm_mbid=None
- WHEN `add()` is called
- THEN `lastfm_mbid` column is stored as NULL

#### SCENARIO-1c: Duplicate add is idempotent
- GIVEN youtube_id="abc123" already exists
- WHEN `add(youtube_id="abc123", ...)` is called again
- THEN the existing record remains unchanged (INSERT OR IGNORE)

#### SCENARIO-1d: Check by mbid excludes NULLs
- GIVEN a rejected song with lastfm_mbid=NULL
- WHEN `is_rejected(lastfm_mbid="any-value")` is called
- THEN it SHALL return False (NULL ≠ "any-value")

#### SCENARIO-1e: Check by artist|title uses normalization
- GIVEN a rejected song with artist="Cher", title="Believe"
- WHEN `is_rejected(artist="cher", title="believe")` is called
- THEN it SHALL return True (case-insensitive, punctuation-stripped)

#### SCENARIO-1f: Remove (unban)
- GIVEN youtube_id="abc123" exists in rejected table
- WHEN `remove(youtube_id="abc123")` is called
- THEN the record is deleted and subsequent `is_rejected(youtube_id="abc123")` returns False

### REQ-2: /rejected_songs slash command

The system SHALL provide a `/rejected_songs` command displaying all rejected songs with a Discord Select menu for unbanning.

#### SCENARIO-2a: Non-empty list
- GIVEN the user invokes `/rejected_songs` and rejected songs exist
- THEN the system SHALL display an embed listing artist, title, and rejection date
- AND each song SHALL appear as a Select menu option

#### SCENARIO-2b: Empty list
- GIVEN the user invokes `/rejected_songs` and no rejected songs exist
- THEN the system SHALL display "No rejected songs"

#### SCENARIO-2c: Unban via select
- GIVEN the user selects a song from the Select menu
- THEN `rejected_repo.remove(youtube_id)` is called
- AND the song becomes eligible for future recommendations
- AND the embed updates to reflect removal
- AND a confirmation message shows the unbanned song's artist and title

### REQ-3: Unban restores recommendability

Once unbanned, a song MUST be eligible for recommendation in the next generation cycle.

#### SCENARIO-3a: Unbanned song passes all dedup filters
- GIVEN a song was rejected then unbanned
- WHEN the next recommendation cycle runs
- THEN `_dedupe_candidates()` SHALL NOT filter it out
- AND `_is_duplicate_music_data()` SHALL NOT filter it out

### REQ-4: Persistence across restarts

Rejected state MUST persist across bot restarts via SQLite.

#### SCENARIO-4a: Rejected songs survive restart
- GIVEN a song was rejected before a bot restart
- WHEN the bot restarts and `RejectedRepository` is instantiated
- THEN `_ensure_table()` creates the table if absent (idempotent)
- AND the previously rejected song remains in the table
- AND recommendation dedup SHALL filter it out