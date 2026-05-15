# Delta for features/music — Track Controls

## ADDED Requirements

### Requirement: Volume Control

The system SHALL provide persistent volume control for the audio player. Volume MUST persist across song transitions. The default volume MUST be 50% (0.5 internal). The volume range MUST be 0.0–1.0 internally, displayed as 0%–100% to users.

#### Scenario: Volume up via button

- GIVEN the player is playing a song at volume 50%
- WHEN the user clicks the volume up button
- THEN the volume MUST increase by 10% (0.1 internal)
- AND the player embed MUST update to show the new volume

#### Scenario: Volume down via button

- GIVEN the player is playing a song at volume 50%
- WHEN the user clicks the volume down button
- THEN the volume MUST decrease by 10% (0.1 internal)
- AND the player embed MUST update to show the new volume

#### Scenario: Volume floor and ceiling

- GIVEN the player is at volume 0%
- WHEN the user clicks volume down
- THEN the volume MUST remain at 0%
- GIVEN the player is at volume 100%
- WHEN the user clicks volume up
- THEN the volume MUST remain at 100%

#### Scenario: Volume persists across songs

- GIVEN the player volume is set to 70%
- WHEN the current song ends and the next song begins
- THEN the next song MUST play at 70% volume

#### Scenario: Volume set via slash command

- GIVEN the user issues `/set_volume 30`
- WHEN the command is processed
- THEN the volume MUST be set to 30% (0.3 internal)
- AND the player embed MUST update to show 30%

#### Scenario: Volume command validation

- GIVEN the user issues `/set_volume 150`
- WHEN the command is processed
- THEN Discord MUST reject the input (app_commands.Range enforces 0–100)

#### Scenario: Volume with no active playback

- GIVEN no song is currently playing
- WHEN the user clicks a volume button
- THEN the system MUST store the volume change for the next song
- AND the interaction MUST be acknowledged

### Requirement: Seek Control

The system SHALL provide seek functionality to move forward or backward within the currently playing track. Seek step MUST be 10 seconds per click. Seek MUST recreate the audio source from the new position using FFmpeg's `-ss` option.

#### Scenario: Seek forward via button

- GIVEN a song has been playing for 30 seconds
- WHEN the user clicks the seek forward button
- THEN playback MUST jump to 40 seconds
- AND the audio source MUST be recreated from the new position

#### Scenario: Seek backward via button

- GIVEN a song has been playing for 45 seconds
- WHEN the user clicks the seek backward button
- THEN playback MUST jump to 35 seconds
- AND the audio source MUST be recreated from the new position

#### Scenario: Seek position floor

- GIVEN a song has been playing for 5 seconds
- WHEN the user clicks the seek backward button
- THEN playback MUST restart from 0 seconds (no negative positions)

#### Scenario: Seek position ceiling

- GIVEN a song is 120 seconds long and playing at 115 seconds
- WHEN the user clicks the seek forward button
- THEN the current song MUST end and playback MUST advance to the next song

#### Scenario: Seek with no active playback

- GIVEN no song is currently playing
- WHEN the user clicks a seek button
- THEN the system MUST respond with "No active playback" and take no action

#### Scenario: Seek with unknown duration

- GIVEN a song is playing but has no duration metadata (duration is None)
- WHEN the user clicks a seek button or issues `/seek`
- THEN the system MUST respond with an ephemeral message indicating the song has no duration info
- AND no seek action MUST be performed

#### Scenario: Seek via slash command

- GIVEN a song has been playing for 20 seconds
- WHEN the user issues `/seek 60`
- THEN playback MUST jump to 60 seconds from the start

#### Scenario: Seek slash command with no duration

- GIVEN a song is playing but duration metadata is None
- WHEN the user issues `/seek 60`
- THEN the system MUST respond with an ephemeral message indicating no duration info
- AND no seek action MUST be performed

### Requirement: Volume and Progress Display

The system SHALL display volume percentage and track progress in the player embed. Volume MUST appear alongside the existing footer text. Progress MUST show current position and total duration in MM:SS format.

#### Scenario: Volume shown in embed

- GIVEN the player volume is 70%
- WHEN the player embed is built
- THEN the embed MUST display "🔊 70%" in the footer or a dedicated field

#### Scenario: Progress shown during playback

- GIVEN a song of duration 3:30 is playing at 1:45
- WHEN the player embed is built
- THEN the embed MUST show "⏱️ 1:45 / 3:30" alongside existing footer information

#### Scenario: Progress with unknown duration

- GIVEN a song has no duration metadata
- WHEN the player embed is built
- THEN the progress MUST show "⏱️ --:-- / --:--" or omit the progress line

## MODIFIED Requirements

### Requirement: MusicData TypedDict

The `MusicData` TypedDict MUST include a `duration` field representing the track length in seconds. The value MAY be `None` when duration metadata is unavailable.

(Previously: `MusicData` only included `internal_id`, `title`, `url`, `uploader`, `view_count`, `id`, `source` — no `duration` field)

#### Scenario: Duration extracted from yt-dlp

- GIVEN yt-dlp returns video metadata with `duration=210`
- WHEN a `MusicData` dict is created from search results
- THEN `music_data["duration"]` MUST equal `210`

#### Scenario: Duration unavailable

- GIVEN yt-dlp returns video metadata without a `duration` field
- WHEN a `MusicData` dict is created from search results
- THEN `music_data["duration"]` MAY be `None`

## MODIFIED Requirements

### Requirement: Audio Playback (play_current)

The `play_current()` method MUST wrap the audio source in a `discord.PCMVolumeTransformer` before playing, using the current volume from `PlayerState`. The method MUST also record `playback_start_time` and apply any pending `seek_offset` when playing after a seek operation.

(Previously: `play_current()` played a raw `FFmpegOpusAudio` source with no volume control and no seek support)

#### Scenario: Play with volume at 50%

- GIVEN PlayerState.volume is 0.5
- WHEN play_current() creates and plays the audio source
- THEN the source MUST be wrapped in PCMVolumeTransformer with volume=0.5

#### Scenario: Play after seek

- GIVEN a seek was performed to position 30 seconds
- WHEN play_current() is called after the seek
- THEN the FFmpegOpusAudio MUST include `-ss 30` in before_options
- AND playback_start_time MUST be recorded as the current time minus 30 seconds (to represent elapsed position)