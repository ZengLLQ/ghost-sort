"""Office document text and metadata extractor (DOCX & XLSX)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from ghostsort.intelligence.extractors.base import BaseExtractor
from ghostsort.safety.resource_limits import ResourceLimits


class OfficeExtractor(BaseExtractor):
    """Extract content from Microsoft Word (.docx) and Excel (.xlsx) files."""

    def can_extract(self, file_path: Path | str, extension: str) -> bool:
        return extension.lower() in {".docx", ".xlsx"}

    def extract(self, file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
        ext = Path(file_path).suffix.lower()

        if not ResourceLimits.can_extract_content(file_path):
            return None, {"error": "File size exceeds extraction limit."}

        if ext == ".docx":
            return self._extract_docx(file_path)
        elif ext == ".xlsx":
            return self._extract_xlsx(file_path)
        return None, {}

    def _extract_docx(self, file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
        try:
            import docx
            doc = docx.Document(str(file_path))
            metadata: Dict[str, Any] = {}

            # Core properties
            cp = doc.core_properties
            if cp.title:
                metadata["title"] = cp.title
            if cp.author:
                metadata["author"] = cp.author
            if cp.created:
                metadata["created"] = str(cp.created)

            # Paragraphs
            paragraphs = []
            for p in doc.paragraphs:
                if p.text:
                    paragraphs.append(p.text)
                if sum(len(x) for x in paragraphs) > 50000:
                    break

            text = "\n".join(paragraphs)
            return ResourceLimits.clamp_text(text), metadata
        except Exception as ex:
            return None, {"error": f"DOCX extract error: {str(ex)}"}

    def _extract_xlsx(self, file_path: Path | str) -> Tuple[Optional[str], Dict[str, Any]]:
        try:
            import openpyxl
            wb = openpyxl.load_workbook(str(file_path), read_only=True, data_only=True)
            metadata: Dict[str, Any] = {
                "sheet_names": wb.sheetnames
            }
            if wb.properties:
                if wb.properties.title:
                    metadata["title"] = wb.properties.title
                if wb.properties.creator:
                    metadata["author"] = wb.properties.creator

            # Read sample cells from the first sheet
            cells = []
            if wb.sheetnames:
                sheet = wb[wb.sheetnames[0]]
                for row in sheet.iter_rows(max_row=100, max_col=20, values_only=True):
                    row_strs = [str(val) for val in row if val is not None]
                    if row_strs:
                        cells.append(" ".join(row_strs))
                    if sum(len(x) for x in cells) > 25000:
                        break

            wb.close()
            text = "\n".join(cells)
            return ResourceLimits.clamp_text(text), metadata
        except Exception as ex:
            return None, {"error": f"XLSX extract error: {str(ex)}"}
