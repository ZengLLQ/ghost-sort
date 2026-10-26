"""Domain policies and thresholds."""
import re
from typing import Set

# Confidence thresholds
CONFIDENCE_HIGH = 0.85
CONFIDENCE_REVIEW = 0.50

# Resource limits
MAX_EXTRACT_FILE_SIZE_BYTES = 50 * 1024 * 1024      # 50 MB
MAX_EXTRACT_TEXT_CHARS = 50000                     # 50k chars
MAX_SAMPLE_HASH_SIZE_BYTES = 64 * 1024             # 64 KB sample
STREAMING_CHUNK_SIZE_BYTES = 128 * 1024            # 128 KB chunks

# Windows reserved names: CON, PRN, AUX, NUL, COM1-9, LPT1-9
WINDOWS_RESERVED_NAMES: Set[str] = {
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9"
}

INVALID_WIN_CHARS_PATTERN = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def is_valid_windows_filename(filename: str) -> bool:
    """Validate that a filename is legal on Windows."""
    if not filename or len(filename) > 255:
        return False
    if INVALID_WIN_CHARS_PATTERN.search(filename):
        return False
    # Check reserved base names (case-insensitive)
    base = filename.split(".")[0].upper()
    if base in WINDOWS_RESERVED_NAMES:
        return False
    if filename.endswith(" ") or filename.endswith("."):
        return False
    return True
