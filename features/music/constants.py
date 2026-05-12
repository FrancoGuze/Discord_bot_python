# Compatibility shim — new code should import from messages.py or config.py directly.
from .messages import *  # noqa: F401,F403
from .config import DB_PATH  # noqa: F401