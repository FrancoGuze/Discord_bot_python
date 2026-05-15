# Design: Track Controls

## Technical Approach

Add volume and seek controls to the music player. Volume wraps the audio source in `discord.PCMVolumeTransformer` and persists in `PlayerState`. Seek stops the current source, recreates `FFmpegOpusAudio` with `-ss <seconds>` in `before_options`, and resumes from the new position. Both features follow the existing pattern: domain types → core logic → use cases → UI buttons + slash commands.

## Architecture Decisions

### Decision: Volume implementation via PCMVolumeTransformer

**Choice**: Wrap `FFmpegOpusAudio` in `discord.PCMVolumeTransformer` at play time
**Alternatives considered**: (1) Modify source volume via FFmpeg audio filter (2) Per-user volume with separate streams
**Rationale**: `PCMVolumeTransformer` is the canonical discord.py pattern — simple, low-latency, and supports real-time volume changes. FFmpeg filter requires source recreation on every change. Per-user volume adds complexity irrelevant for a single-stream bot.

### Decision: Seek via FFmpeg `-ss` parameter

**Choice**: Stop current source → create new `FFmpegOpusAudio` with `-ss <offset>` in `before_options` → play
**Alternatives considered**: (1) FFmpeg `-ss` after `-i` (input seeking vs output seeking) (2) Opus stream timestamp manipulation
**Rationale**: `-ss` before `-i` (output seeking) is fast and seeks to keyframe. Stream timestamp manipulation is unsupported in discord.py. This requires tracking elapsed position in PlayerState.

### Decision: Position tracking via `playback_start_time` + `seek_offset`

**Choice**: Store `playback_start_time: float` (monotonic clock) and `seek_offset: float` (accumulated seek position) in `PlayerState`. Current position = `(time.monotonic() - playback_start_time) + seek_offset`.
**Alternatives considered**: (1) FFmpeg progress callback (unreliable, not in discord.py API) (2) External timer thread (overkill, race conditions)
**Rationale**: monotonic clock + accumulated offset is the simplest correct approach. No external threads, no API hacks. Reset on each new song, update on each seek.

### Decision: Duration from yt-dlp metadata

**Choice**: Add `duration: float | None` to `MusicData` TypedDict, populated during `search_youtube()`
**Alternatives considered**: (1) Separate API call on play (slow) (2) Omit duration (no progress display)
**Rationale**: yt-dlp already returns `duration` in metadata — just extract it. No extra API call needed.

### Decision: Volume step 10%, Seek step 10s as config constants

**Choice**: `VOLUME_STEP = 0.1`, `SEEK_STEP_SECONDS = 10`, `DEFAULT_VOLUME = 0.5` in `config.py`
**Alternatives considered**: Hardcode values
**Rationale**: Follows existing `config.py` pattern for all tunable constants. Easy to adjust without touching logic.

### Decision: Slash command `/set_volume` instead of `/volume`

**Choice**: Command name `/set_volume` with `volume: app_commands.Range[int, 0, 100]` parameter
**Alternatives considered**: `/volume` as dual-purpose (no-arg shows current, with arg sets)
**Rationale**: Separation of concerns — `/set_volume` sets the value, a future `/current_volume` shows it. Clearer intent, simpler implementation.

### Decision: Ephemeral message for seek without duration

**Choice**: When `duration` is None on the current track, seek buttons and `/seek` command MUST respond with an ephemeral message and take no seek action
**Alternatives considered**: (1) Disable buttons visually when duration is None (2) Allow seek anyway without ceiling check
**Rationale**: Disabling buttons requires dynamic view updates per-song which is fragile. Allowing seek without ceiling check risks premature track end. Ephemeral message is the cleanest UX with the least complexity.

## Data Flow

```
User Click (VolumeUp/Down/Seek)
        │
        ▼
  Button.callback()
        │
        ▼
  Use Case (VolumeControlUseCase / SeekControlUseCase)
        │
        ▼
  validate_and_respond() → validate_playback_active()
        │
        ▼
  core/player.py: set_volume() / seek_track()
        │                        │
        │                   ┌────┴────┐
        │                   │ Stop VC  │
        │                   │ Calc pos │
        │                   │ Recreate │
        │                   │ source   │
        │                   │ with -ss │
        │                   │ Play w/  │
        │                   │ PCMVT    │
        │                   └─────────┘
        ▼                        ▼
  PlayerState.volume      PlayerState.seek_offset
  PlayerState.playback_start_time
        │
        ▼
  PlayerPresenter.build_player_embed() → shows volume + progress
```

## File Changes

| File | Action | Description |
|------|--------|-------------|
| `domain/state.py` | Modify | Add `volume: float = 0.5`, `playback_start_time: float \| None = None`, `seek_offset: float = 0.0` to `PlayerState`; add `duration: float \| None` to `MusicData` |
| `domain/transport.py` | Modify | Add `VolumeResult` and `SeekResult` enums (add `NO_DURATION` to SeekResult) |
| `core/player.py` | Modify | Add `set_volume()`, `seek_track()`, `get_current_position()`; modify `play_current()` to wrap source in `PCMVolumeTransformer` and track `playback_start_time` + `seek_offset`; reset seek state on new song |
| `config.py` | Modify | Add `DEFAULT_VOLUME`, `VOLUME_STEP`, `SEEK_STEP_SECONDS` |
| `services/youtube_service.py` | Modify | Extract `duration` from yt-dlp search results and include in `MusicData` dicts |
| `ui/buttons.py` | Modify | Add `VolumeUpButton`, `VolumeDownButton`, `SeekForwardButton`, `SeekBackwardButton` classes |
| `ui/views.py` | Modify | Add 4 buttons to `PlayerView` |
| `ui/presenters.py` | Modify | Add volume percentage and progress (position/duration) to embed |
| `ui/commands.py` | Modify | Add handlers for `/volume` and `/seek` |
| `app/use_cases/volume_control.py` | Create | Use case for volume up/down/set via both buttons and slash command |
| `app/use_cases/seek_control.py` | Create | Use case for seek forward/backward/set via both buttons and slash command |
| `app/use_cases/__init__.py` | Modify | Export new use cases |
| `app/validators.py` | Modify | Add `validate_playback_active(vc) -> bool` for seek validation |
| `messages.py` | Modify | Add `MSG_VOLUME_UP`, `MSG_VOLUME_DOWN`, `MSG_VOLUME_SET`, `MSG_VOLUME_MIN`, `MSG_VOLUME_MAX`, `MSG_SEEK_FORWARD`, `MSG_SEEK_BACKWARD`, `MSG_SEEK_SET`, `MSG_SEEK_NO_DURATION`, `MSG_VOLUME_NO_PLAYBACK`, `MSG_SEEK_NO_PLAYBACK` |
| `cog.py` | Modify | Add `/set_volume` and `/seek` app_commands |

## Interfaces / Contracts

```python
# domain/transport.py — new enums
class VolumeResult(str, Enum):
    INCREASED = "increased"
    DECREASED = "decreased"
    SET = "set"
    ALREADY_MAX = "already_max"
    ALREADY_MIN = "already_min"
    IDLE = "idle"
    UNAVAILABLE = "unavailable"

class SeekResult(str, Enum):
    SEEKED = "seeked"
    SEEKED_TO_START = "seeked_to_start"
    END_OF_TRACK = "end_of_track"
    NO_ACTIVE_PLAYBACK = "no_active_playback"
    UNAVAILABLE = "unavailable"
    NO_DURATION = "no_duration"

# core/player.py — new methods
def set_volume(self, vc: discord.VoiceClient, direction: int = 0, value: float | None = None) -> VolumeResult
async def seek_track(self, vc: discord.VoiceClient, direction: int = 0, position: float | None = None, build_embed=None, build_view=None) -> SeekResult
def get_current_position(self) -> float | None  # returns seconds elapsed

# domain/state.py — new fields on PlayerState
volume: float = 0.5
playback_start_time: float | None = None  # time.monotonic()
seek_offset: float = 0.0  # accumulated seek position in seconds

# domain/state.py — new field on MusicData
duration: float | None  # track length in seconds, None if unavailable
```

## Testing Strategy

| Layer | What to Test | Approach |
|-------|-------------|----------|
| Unit | VolumeResult/SeekResult enum values | Assert all enum members match expected strings |
| Unit | `set_volume()` logic (boundaries, step, set) | Mock VC, assert state.volume changes correctly |
| Unit | `seek_track()` position calculation | Mock VC + time, assert seek_offset and source recreation |
| Unit | `get_current_position()` | Mock `playback_start_time` and `seek_offset`, assert correct elapsed time |
| Integration | Button callbacks → use case → player | Mock interaction, verify correct use case called with right params |
| Integration | `/volume` and `/seek` command handlers | Mock interaction + use case, verify response messages |

Note: No test infrastructure currently exists in this project. Tests can be added later when pytest is configured.

## Migration / Rollout

No migration required. Volume defaults to 0.5, seek_offset to 0.0, duration to None. All new fields have sensible defaults. Existing songs without duration will show `--:--` in the progress display.

## Open Questions

- [ ] Should seek buttons be disabled when song duration is unknown? (Proposal: yes, show disabled state or respond with ephemeral message)
- [ ] Should the `/volume` command show the current volume when called without arguments? (Proposal: yes, treat no-arg as "show current volume")