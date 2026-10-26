"""Editorial Stat Card widget inspired by Origin design tokens."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from ghostsort.ui.theme import (
    COLOR_ABYSS,
    COLOR_ASH,
    COLOR_CLOUD,
    COLOR_PURE,
    COLOR_STEEL,
    get_mono_font,
    get_ui_font,
)


class StatCard(QFrame):
    """Reusable statistical card with monospace eyebrow and clean typography."""

    def __init__(
        self,
        eyebrow: str,
        value: str,
        subtitle: str = "",
        accent_color: Optional[str] = None,
        parent=None
    ):
        super().__init__(parent)
        self.setObjectName("StatBlock")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(6)

        # Eyebrow
        self.lbl_eyebrow = QLabel(eyebrow.upper())
        self.lbl_eyebrow.setFont(get_mono_font(11, 500))
        self.lbl_eyebrow.setStyleSheet(f"color: {accent_color or COLOR_ASH}; letter-spacing: 1px;")
        layout.addWidget(self.lbl_eyebrow)

        # Primary Big Value
        self.lbl_value = QLabel(value)
        self.lbl_value.setFont(get_ui_font(28, 600))
        self.lbl_value.setStyleSheet(f"color: {COLOR_PURE};")
        layout.addWidget(self.lbl_value)

        # Subtitle
        if subtitle:
            self.lbl_sub = QLabel(subtitle)
            self.lbl_sub.setFont(get_ui_font(13, 400))
            self.lbl_sub.setStyleSheet(f"color: {COLOR_ASH};")
            layout.addWidget(self.lbl_sub)

    def set_value(self, value: str):
        self.lbl_value.setText(value)

    def set_subtitle(self, sub: str):
        if hasattr(self, "lbl_sub"):
            self.lbl_sub.setText(sub)
