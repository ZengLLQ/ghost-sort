"""Extractor registry for document, media, and text formats."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ghostsort.intelligence.extractors.archive import ZipExtractor
from ghostsort.intelligence.extractors.audio import AudioExtractor
from ghostsort.intelligence.extractors.base import BaseExtractor
from ghostsort.intelligence.extractors.images import ImageExtractor
from ghostsort.intelligence.extractors.office import OfficeExtractor
from ghostsort.intelligence.extractors.pdf import PdfExtractor
from ghostsort.intelligence.extractors.text import TextExtractor
from ghostsort.intelligence.extractors.video import VideoExtractor

EXTRACTORS: List[BaseExtractor] = [
    PdfExtractor(),
    OfficeExtractor(),
    ImageExtractor(),
    AudioExtractor(),
    VideoExtractor(),
    ZipExtractor(),
    TextExtractor(),
]


def extract_file_content(file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
    """Find appropriate extractor and extract content and metadata safely."""
    p = Path(file_path)
    ext = p.suffix.lower()

    for extractor in EXTRACTORS:
        if extractor.can_extract(p, ext):
            return extractor.extract(p)

    return None, {}
