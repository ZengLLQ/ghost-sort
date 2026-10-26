"""Video metadata extractor using mutagen for MP4/MOV/M4V containers."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from ghostsort.intelligence.extractors.base import BaseExtractor


class VideoExtractor(BaseExtractor):
    """Extract stream information, dimensions, and metadata tags from video files."""

    def can_extract(self, file_path: Path | str, extension: str) -> bool:
        return extension.lower() in {".mp4", ".m4v", ".mov"}

    def extract(self, file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
        metadata: Dict[str, Any] = {}
        try:
            import mutagen
            from mutagen.mp4 import MP4

            video = MP4(str(file_path))
            if video and video.info:
                info = video.info
                metadata["duration_seconds"] = round(getattr(info, "length", 0.0), 1)
                metadata["bitrate"] = getattr(info, "bitrate", 0)
                if hasattr(info, "codec"):
                    metadata["codec"] = str(info.codec)
                if hasattr(info, "width") and hasattr(info, "height"):
                    metadata["width"] = info.width
                    metadata["height"] = info.height

            # Extract tags if available
            if video and video.tags:
                for key, tag_name in [("\xa9nam", "title"), ("\xa9ART", "artist"), ("\xa9day", "date")]:
                    if key in video.tags:
                        val = video.tags[key]
                        metadata[tag_name] = str(val[0]) if isinstance(val, (list, tuple)) else str(val)

            parts = []
            if "duration_seconds" in metadata:
                parts.append(f"Duration: {metadata['duration_seconds']}s")
            if "width" in metadata and "height" in metadata:
                parts.append(f"Resolution: {metadata['width']}x{metadata['height']}")
            if "bitrate" in metadata and metadata["bitrate"] > 0:
                parts.append(f"Bitrate: {metadata['bitrate'] // 1000} kbps")
            if "title" in metadata:
                parts.append(f"Title: {metadata['title']}")

            summary = "Video: " + " · ".join(parts) if parts else "Video container (MP4/MOV)"
            return summary, metadata

        except Exception as ex:
            return None, {"error": f"Video extract error: {str(ex)}"}
