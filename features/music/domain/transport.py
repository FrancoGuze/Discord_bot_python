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
