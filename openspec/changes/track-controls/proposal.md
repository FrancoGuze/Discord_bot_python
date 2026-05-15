# Change Proposal: track-controls

## Why

The music player currently supports pause/resume, skip, rewind, loop, shuffle, and AI recommendations — but lacks **inline track controls**: there is no way to adjust volume or seek within the currently playing track. Users must rely on Discord's native (per-user) volume slider, which doesn't persist and doesn't update the player embed. Seeking is impossible without restarting the song from the beginning.

Adding volume and seek controls provides parity with standard music bot UX and lets users fine-tune their playback experience directly from the player embed buttons.

## What Changes

### Volume controls
- Add `VolumeUpButton` and `VolumeDownButton` to `PlayerView`
- Volume persists across songs (stored in `PlayerState`)
- Default volume: 50% (0.5 internal), range 0.0–1.0, step 10% per click
- Wrap audio source in `discord.PCMVolumeTransformer` during playback
- Add `/volume` slash command accepting an integer 0–100, converting to internal 0.0–1.0

### Seek controls
- Add `SeekForwardButton` and `SeekBackwardButton` to `PlayerView`
- Seek step: 10 seconds per click
- Seek requires: stop current → recreate `FFmpegOpusAudio` with `-ss <seconds>` in `before_options` → play new source
- Track `playback_start_time` in `PlayerState` to calculate current position
- Add `duration` field to `MusicData` TypedDict (extracted from yt-dlp metadata)
- Add `playback_position` property/method to calculate elapsed time + accumulated seek offset

### Embed enhancements
- Show current volume percentage in player embed footer
- Show track progress: current position / total duration

### Slash commands
- `/volume` command with `volume: app_commands.Range[int, 0, 100]` parameter
- `/seek` command with `seconds: int` parameter (seek to absolute position)

## Scope

In scope:
- Volume up/down buttons + volume persistence + PCMVolumeTransformer wrapping
- Seek forward/backward buttons + seek implementation via FFmpeg `-ss`
- Duration extraction from yt-dlp and addition to MusicData
- Volume and progress display in player embed
- `/volume` and `/seek` slash commands

Out of scope:
- Equalizer / bass boost
- Per-user volume (volume is server-wide, bot-side)
- Queue reordering via drag-and-drop
- Change to the underlying audio library (stays FFmpeg + yt-dlp)

## Rollback Plan

Each feature (volume, seek, embed progress) is independent:
- **Volume rollback**: Remove PCMVolumeTransformer wrapping, revert PlayerState.volume to default 1.0, remove volume buttons from PlayerView, remove `/volume` command. Player works as before at 100%.
- **Seek rollback**: Remove seek buttons, remove playback_start_time from state, revert play_current to not accept seek offset. Player works as before (no seeking).
- **Embed rollback**: Remove volume/progress from presenters.

## Affected Modules

- `features/music/domain/state.py` → ADD `volume`, `playback_start_time`, `seek_offset`; ADD `duration` to `MusicData`
- `features/music/domain/transport.py` → ADD `VolumeResult`, `SeekResult` enums
- `features/music/core/player.py` → MODIFY `play_current()` (wrap source in PCMVolumeTransformer, track start time), ADD `set_volume()`, `seek_track()`
- `features/music/config.py` → ADD `DEFAULT_VOLUME`, `VOLUME_STEP`, `SEEK_STEP_SECONDS`
- `features/music/services/youtube_service.py` → MODIFY to extract `duration` from yt-dlp metadata
- `features/music/ui/buttons.py` → ADD `VolumeUpButton`, `VolumeDownButton`, `SeekForwardButton`, `SeekBackwardButton`
- `features/music/ui/views.py` → ADD 4 buttons to `PlayerView`
- `features/music/ui/presenters.py` → MODIFY `build_player_embed()` to show volume + progress
- `features/music/ui/commands.py` → ADD `volume` and `seek` command handlers
- `features/music/app/use_cases/` → ADD `volume_control.py`, `seek_control.py`
- `features/music/app/validators.py` → ADD `validate_playback_active()` for seek
- `features/music/messages.py` → ADD volume/seek feedback messages
- `features/music/cog.py` → ADD `/volume` and `/seek` app_commands