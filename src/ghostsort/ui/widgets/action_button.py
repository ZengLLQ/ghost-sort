"""Custom styled buttons matching the GhostSort design system."""
from __future__ import annotations

from PySide6.QtCore import QSize
from PySide6.QtWidgets import QPushButton

from ghostsort.ui.theme import get_ui_font


class PrimaryButton(QPushButton):
    """Primary high-contrast CTA button (#ffffff fill, #000000 text)."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setObjectName("PrimaryCTA")
        self.setFont(get_ui_font(14, 600))
        self.setMinimumHeight(38)


class GhostButton(QPushButton):
    """Secondary ghost outline button."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setObjectName("GhostButton")
        self.setFont(get_ui_font(13, 500))
        self.setMinimumHeight(34)


class DangerButton(QPushButton):
    """Muted danger action button."""

    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setObjectName("DangerButton")
        self.setFont(get_ui_font(13, 500))
        self.setMinimumHeight(34)
