"""Floating non-blocking toast notification widget."""
from __future__ import annotations

from PySide6.QtCore import QPropertyAnimation, QTimer, Qt
from PySide6.QtWidgets import QGraphicsOpacityEffect, QLabel

from ghostsort.ui.theme import (
    COLOR_ABYSS,
    COLOR_CLOUD,
    COLOR_IRIS_GLEAM,
    COLOR_STEEL,
    get_ui_font,
)


class Toast(QLabel):
    """Temporary toast notification."""

    def __init__(self, message: str, parent=None, duration_ms: int = 3000):
        super().__init__(message, parent)
        self.setFont(get_ui_font(13, 500))
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(f"""
            background-color: {COLOR_ABYSS};
            color: {COLOR_CLOUD};
            border: 1px solid {COLOR_IRIS_GLEAM};
            border-radius: 8px;
            padding: 10px 20px;
        """)
        self.adjustSize()

        # Position at bottom-right of parent
        if parent:
            x = parent.width() - self.width() - 30
            y = parent.height() - self.height() - 30
            self.move(x, y)

        self.show()

        # Auto-hide timer
        QTimer.singleShot(duration_ms, self.deleteLater)
