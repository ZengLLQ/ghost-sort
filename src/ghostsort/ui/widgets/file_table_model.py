"""High-performance Qt AbstractTableModel for files and operations."""
from __future__ import annotations

from datetime import datetime
from typing import Any, List, Optional

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor

from ghostsort.domain.models import FileRecord
from ghostsort.ui.theme import (
    COLOR_ASH,
    COLOR_CLOUD,
    COLOR_CYAN_SIGNAL,
    COLOR_IRIS_GLEAM,
    COLOR_ORCHID_BLOOM,
    COLOR_PALE_IRIS,
    COLOR_PURE,
)


def format_bytes(size: int) -> str:
    """Format bytes into readable string."""
    if size < 1024:
        return f"{size} B"
    elif size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    elif size < 1024 * 1024 * 1024:
        return f"{size / (1024 * 1024):.1f} MB"
    else:
        return f"{size / (1024 * 1024 * 1024):.2f} GB"


class FileTableModel(QAbstractTableModel):
    """Model for high-performance rendering of thousands of files."""

    COLUMNS = [
        "File Name",
        "Category",
        "Confidence",
        "Size",
        "Type",
        "Modified Date",
        "Review Status",
        "Full Path",
    ]

    def __init__(self, files: Optional[List[FileRecord]] = None, parent=None):
        super().__init__(parent)
        self._files: List[FileRecord] = files or []

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._files)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self.COLUMNS)

    def headerData(self, section: int, orientation: Qt.Orientation, role=Qt.ItemDataRole.DisplayRole) -> Any:
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.COLUMNS[section]
        return None

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not (0 <= index.row() < len(self._files)):
            return None

        file = self._files[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.DisplayRole:
            if col == 0:
                return file.name
            elif col == 1:
                return file.category
            elif col == 2:
                pct = int(file.confidence * 100)
                return f"{pct}% ({file.confidence_band})"
            elif col == 3:
                return format_bytes(file.size_bytes)
            elif col == 4:
                return file.extension.upper().lstrip(".")
            elif col == 5:
                dt = datetime.fromtimestamp(file.modified_at)
                return dt.strftime("%Y-%m-%d %H:%M")
            elif col == 6:
                if file.mismatch_detected:
                    return "Signature Mismatch!"
                elif file.needs_review:
                    return "Review Required"
                elif file.is_duplicate:
                    return "Duplicate Copy"
                return "Ready"
            elif col == 7:
                return file.path

        elif role == Qt.ItemDataRole.ForegroundRole:
            if col == 2:
                if file.confidence >= 0.85:
                    return QColor(COLOR_CYAN_SIGNAL)
                elif file.confidence >= 0.50:
                    return QColor(COLOR_IRIS_GLEAM)
                else:
                    return QColor(COLOR_ASH)
            elif col == 6:
                if file.mismatch_detected:
                    return QColor("#ff6b6b")
                elif file.needs_review:
                    return QColor(COLOR_ORCHID_BLOOM)
                elif file.is_duplicate:
                    return QColor(COLOR_PALE_IRIS)
                return QColor(COLOR_ASH)
            elif col == 0:
                return QColor(COLOR_PURE)

        elif role == Qt.ItemDataRole.TextAlignmentRole:
            if col in {2, 3, 4}:
                return Qt.AlignmentFlag.AlignCenter
            return Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft

        return None

    def get_file(self, row: int) -> Optional[FileRecord]:
        if 0 <= row < len(self._files):
            return self._files[row]
        return None

    def set_files(self, files: List[FileRecord]):
        self.beginResetModel()
        self._files = files
        self.endResetModel()
