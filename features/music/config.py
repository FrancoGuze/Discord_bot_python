"""Infrastructure and service configuration.

All configuration constants — database paths, API keys, timeouts,
thresholds, and model names — live here. Services import what they
need from this module instead of hardcoding values.

Environment variables:
  - HF_API_KEY: HuggingFace Inference API key (required for AI tag extraction)
  - LASTFM_API_KEY: Last.fm API key (required for recommendation cascade)
"""

import os

# ── Database ──────────────────────────────────────────────────────
DB_PATH = "features/music/infrastructure/music.db"

# ── Last.fm API ───────────────────────────────────────────────────
LASTFM_API_KEY = os.environ.get("LASTFM_API_KEY", "")
LASTFM_BASE_URL = "http://ws.audioscrobbler.com/2.0/"
LASTFM_REQUEST_TIMEOUT = 5          # seconds per request
LASTFM_MAX_RETRIES = 3              # for 5xx and code 11 (service offline)
LASTFM_RETRY_BACKOFF = 1.0          # initial backoff in seconds (doubles each retry)
LASTFM_CACHE_TTL = 300              # seconds (5 minutes)
LASTFM_CACHE_MAXSIZE = 256          # max cached entries

# ── HuggingFace Inference API ──────────────────────────────────────
HF_API_KEY = os.environ.get("HF_API_KEY", "")
HF_MODEL = "deepseek-ai/DeepSeek-V4-Pro:novita"     #"mistralai/Mistral-7B-Instruct-v0.2:featherless-ai"
HF_TIMEOUT_SECONDS = 20                             # seconds per inference call
HF_MAX_RETRIES = 2                                  # retries for HF API calls
HF_MAX_TOKENS = 350                                 # max response tokens

# ── Recommendation engine thresholds ──────────────────────────────
REC_MIN_USER_SONGS = 3               # minimum user songs to trigger recommendations
REC_REMAINING_THRESHOLD = 2         # remaining songs to trigger (queue running low)
REC_COOLDOWN_SECONDS = 90            # seconds between recommendation generations
REC_DEFAULT_COUNT = 10                # how many songs to recommend per generation
REC_CASCADE_MIN_RESULTS = 0          # minimum results before cascading to next level
REC_TOP_TAGS_LIMIT = 200              # max tags to fetch from Last.fm for AI prompt constraint
REC_LEVEL_1_ENABLED = True            # track.getSimilar per seed song
REC_LEVEL_2_ENABLED = True            # artist.getSimilar + artist.getTopTracks
REC_LEVEL_2B_ENABLED = True           # vibe tags → tag.getTopTracks (requires vibe set)
REC_LEVEL_3_ENABLED = True            # AI tag extraction → tag.getTopTracks

# ── Track controls ────────────────────────────────────────────────────
DEFAULT_VOLUME = 0.5                  # 50%, range 0.0–1.0
VOLUME_STEP = 0.1                     # 10% per button press
SEEK_STEP_SECONDS = 10                # seconds to seek per button press