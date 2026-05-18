import re


def normalize_title(title: str) -> str:
    """Normalize a title for deduplication comparisons."""
    lowered = title.lower().strip()
    lowered = re.sub(r"\s+", " ", lowered)
    lowered = re.sub(r"[^\w\s]", "", lowered)
    return lowered.strip()
