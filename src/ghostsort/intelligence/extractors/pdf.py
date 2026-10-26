"""PDF content and metadata extractor using pypdf."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from ghostsort.intelligence.extractors.base import BaseExtractor
from ghostsort.safety.resource_limits import ResourceLimits


class PdfExtractor(BaseExtractor):
    """Extract text and document metadata from PDF files."""

    def can_extract(self, file_path: Path | str, extension: str) -> bool:
        return extension.lower() == ".pdf"

    def extract(self, file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
        extracted_text_parts = []
        metadata: Dict[str, Any] = {}

        if not ResourceLimits.can_extract_content(file_path):
            return None, {"error": "File size exceeds extraction limit."}

        try:
            from pypdf import PdfReader
            reader = PdfReader(str(file_path))

            # Extract document metadata
            if reader.metadata:
                for k, v in reader.metadata.items():
                    clean_k = k.lstrip("/").lower()
                    if v and isinstance(v, (str, int, float)):
                        metadata[clean_k] = str(v)

            metadata["page_count"] = len(reader.pages)

            # Extract text from up to 25 pages
            for i, page in enumerate(reader.pages[:25]):
                text = page.extract_text()
                if text:
                    extracted_text_parts.append(text)
                if sum(len(p) for p in extracted_text_parts) > 50000:
                    break

            combined_text = "\n".join(extracted_text_parts)
            return ResourceLimits.clamp_text(combined_text), metadata

        except Exception as ex:
            return None, {"error": f"PDF parse error: {str(ex)}"}
