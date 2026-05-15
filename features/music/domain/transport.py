from enum import Enum


class PauseResumeResult(str, Enum):
    PAUSED = "paused"
    RESUMED = "resumed"
    IDLE = "idle"
    UNAVAILABLE = "unavailable"


class TransportResult(str, Enum):
    ADVANCED = "advanced"
    REWOUND = "rewound"
    NO_ACTIVE_PLAYBACK = "no_active_playback"
    UNAVAILABLE = "unavailable"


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
