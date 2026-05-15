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


class FavouriteResult(str, Enum):
    ADDED = "added"
    REMOVED = "removed"
    ALREADY_EXISTS = "already_exists"
    NOT_FOUND = "not_found"
    NO_SONG = "no_song"
    UNAVAILABLE = "unavailable"
