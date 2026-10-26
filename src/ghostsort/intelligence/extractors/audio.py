"""Audio tags and metadata extractor using mutagen."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from ghostsort.intelligence.extractors.base import BaseExtractor


class AudioExtractor(BaseExtractor):
    """Extract tags and audio metadata from MP3, FLAC, M4A, OGG, WAV."""

    def can_extract(self, file_path: Path | str, extension: str) -> bool:
        return extension.lower() in {".mp3", ".flac", ".m4a", ".ogg", ".wav"}

    def extract(self, file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
        metadata: Dict[str, Any] = {}
        try:
            import mutagen

            audio = mutagen.File(str(file_path))
            if audio is None:
                return None, {}

            if audio.info:
                metadata["duration_seconds"] = round(getattr(audio.info, "length", 0.0), 1)
                metadata["bitrate"] = getattr(audio.info, "bitrate", 0)

            # Extract common tag fields
            if audio.tags:
                for key in ["title", "artist", "album", "genre", "date"]:
                    val = audio.tags.get(key)
                    if val:
                        metadata[key] = str(val[0]) if isinstance(val, (list, tuple)) else str(val)

            parts = []
            if "title" in metadata:
                parts.append(f"Title: {metadata['title']}")
            if "artist" in metadata:
                parts.append(f"Artist: {metadata['artist']}")
            if "album" in metadata:
                parts.append(f"Album: {metadata['album']}")

            text_summary = " - ".join(parts) if parts else None
            return text_summary, metadata
        except Exception as ex:
            return None, {"error": f"Audio extract error: {str(ex)}"}
