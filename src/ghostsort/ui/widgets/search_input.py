"""Search input field with clear action."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLineEdit

from ghostsort.ui.theme import COLOR_ASH, COLOR_PURE, get_ui_font


class SearchInput(QLineEdit):
    """Refined search input field with clear button."""

    search_submitted = Signal(str)

    def __init__(self, placeholder: str = "Search files, categories, metadata...", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.setFont(get_ui_font(13, 400))
        self.setClearButtonEnabled(True)
        self.setMinimumHeight(36)
        self.returnPressed.connect(lambda: self.search_submitted.emit(self.text()))
