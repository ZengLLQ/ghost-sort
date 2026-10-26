"""Base class for format-specific metadata and content extractors."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


class BaseExtractor(ABC):
    """Abstract interface for local format extractors."""

    @abstractmethod
    def can_extract(self, file_path: Path | str, extension: str) -> bool:
        """True if this extractor supports the given file format."""
        pass

    @abstractmethod
    def extract(self, file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
        """
        Extract text content and key metadata safely.
        Returns (extracted_text, metadata_dict).
        Must never raise unhandled exceptions.
        """
        pass
