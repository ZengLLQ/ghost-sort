"""ZIP archive metadata extractor without extracting archive contents."""
from __future__ import annotations

import zipfile
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from ghostsort.intelligence.extractors.base import BaseExtractor
from ghostsort.safety.resource_limits import ResourceLimits


class ZipExtractor(BaseExtractor):
    """Safely inspect ZIP archives without automatic extraction."""

    def can_extract(self, file_path: Path | str, extension: str) -> bool:
        return extension.lower() in {".zip", ".cbz"}

    def extract(self, file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
        metadata: Dict[str, Any] = {}
        try:
            with zipfile.ZipFile(str(file_path), "r") as zf:
                infolist = zf.infolist()
                total_files = len(infolist)
                total_uncompressed = sum(info.file_size for info in infolist)
                is_encrypted = any(info.flag_bits & 0x1 for info in infolist)

                # Collect sample filenames
                sample_names = [info.filename for info in infolist[:30]]

                metadata["file_count"] = total_files
                metadata["uncompressed_bytes"] = total_uncompressed
                metadata["is_encrypted"] = is_encrypted
                metadata["sample_files"] = sample_names

                # Check if archive contains specific project manifests
                manifests = []
                for info in infolist:
                    fname = Path(info.filename).name.lower()
                    if fname in {"package.json", "cargo.toml", "pyproject.toml", "pom.xml", "build.gradle"}:
                        manifests.append(fname)
                if manifests:
                    metadata["project_manifests"] = manifests

                summary_parts = [
                    f"ZIP Archive containing {total_files} files",
                    f"Uncompressed size: {total_uncompressed:,} bytes",
                ]
                if is_encrypted:
                    summary_parts.append("(Password Protected / Encrypted)")
                if manifests:
                    summary_parts.append(f"Manifests: {', '.join(manifests)}")
                if sample_names:
                    summary_parts.append(f"Contents: {', '.join(sample_names[:10])}")

                summary = " | ".join(summary_parts)
                return ResourceLimits.clamp_text(summary), metadata

        except Exception as ex:
            return None, {"error": f"ZIP parse error: {str(ex)}"}
