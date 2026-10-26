"""Plain text and source code content extractor."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from ghostsort.intelligence.extractors.base import BaseExtractor
from ghostsort.safety.resource_limits import ResourceLimits

TEXT_EXTENSIONS = {
    ".txt", ".md", ".py", ".rs", ".js", ".ts", ".tsx", ".jsx",
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".sql",
    ".html", ".css", ".scss", ".xml", ".sh", ".bat", ".ps1", ".c", ".cpp", ".h"
}


class TextExtractor(BaseExtractor):
    """Extract plain text and source code up to configured resource limits."""

    def can_extract(self, file_path: Path | str, extension: str) -> bool:
        return extension.lower() in TEXT_EXTENSIONS

    def extract(self, file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
        metadata: Dict[str, Any] = {}

        if not ResourceLimits.can_extract_content(file_path):
            return None, {"error": "File size exceeds extraction limit."}

        # Try UTF-8 first, fallback to latin-1
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read(50000)
                metadata["line_count"] = content.count("\n") + 1
                return ResourceLimits.clamp_text(content), metadata
        except Exception as ex:
            return None, {"error": f"Text read error: {str(ex)}"}
