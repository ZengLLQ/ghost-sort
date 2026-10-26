"""Rounded pill badge widget for categories and status."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

from ghostsort.ui.theme import (
    COLOR_ASH,
    COLOR_CLOUD,
    COLOR_GRAPHITE,
    COLOR_STEEL,
    get_mono_font,
)


class PillBadge(QLabel):
    """Compact tag-style pill badge with 9999px radius."""

    def __init__(
        self,
        text: str,
        bg_color: str = COLOR_GRAPHITE,
        text_color: str = COLOR_CLOUD,
        border_color: str = COLOR_STEEL,
        parent=None
    ):
        super().__init__(text, parent)
        self.setFont(get_mono_font(11, 500))
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(f"""
            background-color: {bg_color};
            color: {text_color};
            border: 1px solid {border_color};
            border-radius: 9999px;
            padding: 3px 10px;
        """)
