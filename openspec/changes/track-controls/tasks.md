# Tasks: track-controls

## Phase 1: Foundation — Domain types and config

- [ ] 1.1 Add `duration: float | None` to `MusicData` TypedDict in `domain/state.py`
- [ ] 1.2 Add `volume: float = 0.5`, `playback_start_time: float | None = None`, `seek_offset: float = 0.0` to `PlayerState` dataclass in `domain/state.py`
- [ ] 1.3 Create `VolumeResult` and `SeekResult` enums in `domain/transport.py`
- [ ] 1.4 Add `DEFAULT_VOLUME = 0.5`, `VOLUME_STEP = 0.1`, `SEEK_STEP_SECONDS = 10`, `VOLUME_DISPLAY_MIN = 0`, `VOLUME_DISPLAY_MAX = 1.0` to `config.py`
- [ ] 1.5 Add volume/seek messages to `messages.py`: `MSG_VOLUME_UP`, `MSG_VOLUME_DOWN`, `MSG_VOLUME_SET`, `MSG_VOLUME_MIN`, `MSG_VOLUME_MAX`, `MSG_SEEK_FORWARD`, `MSG_SEEK_BACKWARD`, `MSG_SEEK_SET`, `MSG_SEEK_NO_DURATION`, `MSG_VOLUME_NO_PLAYBACK`, `MSG_SEEK_NO_PLAYBACK`

## Phase 2: Core — Player logic and YouTube metadata

- [ ] 2.1 Modify `services/youtube_service.py` `search_youtube()` to extract `duration` from yt-dlp metadata and include it in each `MusicData` dict returned
- [ ] 2.2 Add `set_volume(vc, direction=0, value=None) -> VolumeResult` to `core/player.py`: handle up/down/set, clamp to 0.0–1.0, apply to `vc.source.volume` if `PCMVolumeTransformer`
- [ ] 2.3 Add `get_current_position() -> float | None` to `core/player.py`: calculate elapsed seconds using `playback_start_time` + `seek_offset`
- [ ] 2.4 Add `seek_track(vc, direction=0, position=None, build_embed, build_view) -> SeekResult` to `core/player.py`: stop current source, calculate new position, recreate source with `-ss`, update `seek_offset` and `playback_start_time`, play new source
- [ ] 2.5 Modify `play_current()` in `core/player.py`: wrap source in `discord.PCMVolumeTransformer(source, volume=self.state.volume)`, record `playback_start_time = time.monotonic()`, reset `seek_offset = 0.0` for non-seek plays
- [ ] 2.6 Add `validate_playback_active(vc) -> bool` to `app/validators.py`: returns True only if `vc.is_playing()` or `vc.is_paused()`

## Phase 3: Application — Use cases

- [ ] 3.1 Create `app/use_cases/volume_control.py` with `VolumeControlUseCase`: `execute(cog, interaction, direction=0, value=None) -> tuple[bool, str]`
- [ ] 3.2 Create `app/use_cases/seek_control.py` with `SeekControlUseCase`: `execute(cog, interaction, direction=0, position=None) -> tuple[bool, SeekResult]` — return `SeekResult.NO_DURATION` when `current_song["duration"]` is None, sending ephemeral message
- [ ] 3.3 Update `app/use_cases/__init__.py` to export `VolumeControlUseCase` and `SeekControlUseCase`

## Phase 4: UI — Buttons, views, presenters, commands

- [ ] 4.1 Add `VolumeUpButton`, `VolumeDownButton`, `SeekForwardButton`, `SeekBackwardButton` to `ui/buttons.py` — seek buttons respond with ephemeral message when `duration` is None
- [ ] 4.2 Add the 4 new buttons to `PlayerView` in `ui/views.py`
- [ ] 4.3 Modify `PlayerPresenter.build_player_embed()` to show volume percentage and track progress (position/duration) in the embed
- [ ] 4.4 Add `set_volume` and `seek` command handlers to `ui/commands.py`
- [ ] 4.5 Add `/set_volume` and `/seek` app_commands to `cog.py`
- [ ] 4.6 Update `ui/views.py` import line to include new button classes

## Phase 5: Verification

- [ ] 5.1 Verify volume up/down buttons adjust state and apply PCMVolumeTransformer correctly
- [ ] 5.2 Verify `/set_volume` slash command sets absolute volume and updates embed
- [ ] 5.3 Verify seek forward/backward stops source, recreates with `-ss`, resumes playback
- [ ] 5.4 Verify `/seek` slash command seeks to absolute position
- [ ] 5.5 Verify embed shows volume percentage and track progress with duration
- [ ] 5.6 Verify seek floor (position clamped to 0) and ceiling (advances to next song)
- [ ] 5.7 Verify seek buttons respond with ephemeral message when song has no duration
- [ ] 5.8 Verify volume persists across song transitions