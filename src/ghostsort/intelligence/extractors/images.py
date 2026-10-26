"""Image metadata and EXIF extractor using Pillow."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from ghostsort.intelligence.extractors.base import BaseExtractor


class ImageExtractor(BaseExtractor):
    """Extract metadata (dimensions, EXIF) from image files."""

    def can_extract(self, file_path: Path | str, extension: str) -> bool:
        return extension.lower() in {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff"}

    def extract(self, file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
        metadata: Dict[str, Any] = {}
        try:
            from PIL import ExifTags, Image

            with Image.open(str(file_path)) as img:
                metadata["width"] = img.width
                metadata["height"] = img.height
                metadata["format"] = img.format
                metadata["mode"] = img.mode

                exif = img.getexif()
                if exif:
                    for tag_id, val in exif.items():
                        tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                        if isinstance(val, (str, int, float)):
                            metadata[tag_name] = str(val)

            summary = f"Image format: {metadata.get('format')}, {metadata.get('width')}x{metadata.get('height')}"
            return summary, metadata
        except Exception as ex:
            return None, {"error": f"Image extract error: {str(ex)}"}
