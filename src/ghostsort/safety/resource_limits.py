"""Resource limits and thresholds enforcement."""
from __future__ import annotations

import os
from pathlib import Path

from ghostsort.domain.policies import (
    MAX_EXTRACT_FILE_SIZE_BYTES,
    MAX_EXTRACT_TEXT_CHARS,
)


class ResourceLimits:
    """Safeguards preventing resource exhaustion on large/malformed files."""

    @staticmethod
    def can_extract_content(file_path: Path | str) -> bool:
        """Check if file size allows full text/metadata extraction."""
        try:
            sz = os.path.getsize(file_path)
            return sz <= MAX_EXTRACT_FILE_SIZE_BYTES
        except Exception:
            return False

    @staticmethod
    def clamp_text(text: str) -> str:
        """Limit extracted text to maximum indexing character threshold."""
        if not text:
            return ""
        if len(text) > MAX_EXTRACT_TEXT_CHARS:
            return text[:MAX_EXTRACT_TEXT_CHARS] + " ... [TRUNCATED BY RESOURCE LIMIT]"
        return text
