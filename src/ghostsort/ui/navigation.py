"""Sidebar navigation component for GhostSort desktop application."""
from __future__ import annotations

from typing import Callable, Dict

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ghostsort.ui.theme import (
    COLOR_ABYSS,
    COLOR_ASH,
    COLOR_CLOUD,
    COLOR_CYAN_SIGNAL,
    COLOR_IRIS_GLEAM,
    COLOR_PURE,
    COLOR_STEEL,
    get_display_font,
    get_mono_font,
    get_ui_font,
)


class NavigationSidebar(QFrame):
    """Refined desktop navigation sidebar."""

    page_selected = Signal(str)

    NAV_ITEMS = [
        ("overview", "Overview"),
        ("scan", "Scan & Inventory"),
        ("intelligence", "Intelligence"),
        ("explorer", "File Explorer"),
        ("review", "Review & Organize"),
        ("duplicates", "Duplicates"),
        ("search", "Search"),
        ("activity", "Activity Journal"),
        ("settings", "Settings"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(240)
        self.buttons: Dict[str, QPushButton] = {}
        self.current_page = "overview"

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 28, 16, 20)
        layout.setSpacing(6)

        # Brand Header
        lbl_brand = QLabel("GHOSTSORT")
        lbl_brand.setFont(get_display_font(20, 300))
        lbl_brand.setStyleSheet(f"color: {COLOR_PURE}; letter-spacing: 2px;")
        layout.addWidget(lbl_brand)

        lbl_edition = QLabel("File Intelligence")
        lbl_edition.setFont(get_mono_font(10, 400))
        lbl_edition.setStyleSheet(f"color: {COLOR_ASH}; letter-spacing: 1px;")
        layout.addWidget(lbl_edition)

        layout.addSpacing(24)

        # Navigation Buttons
        for page_id, label in self.NAV_ITEMS:
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setProperty("active", "false")
            btn.clicked.connect(lambda checked=False, pid=page_id: self.select_page(pid))
            self.buttons[page_id] = btn
            layout.addWidget(btn)

        layout.addStretch()

        # Status badge at sidebar footer
        status_box = QHBoxLayout()
        self.dot = QLabel("●")
        self.dot.setStyleSheet(f"color: {COLOR_CYAN_SIGNAL}; font-size: 10px;")
        status_box.addWidget(self.dot)

        self.lbl_status = QLabel("Local Engine Ready")
        self.lbl_status.setFont(get_mono_font(11, 400))
        self.lbl_status.setStyleSheet(f"color: {COLOR_ASH};")
        status_box.addWidget(self.lbl_status)
        status_box.addStretch()

        layout.addLayout(status_box)

        # Initial selection
        self.select_page("overview")

    def select_page(self, page_id: str):
        self.current_page = page_id
        for pid, btn in self.buttons.items():
            is_active = (pid == page_id)
            btn.setProperty("active", "true" if is_active else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

        self.page_selected.emit(page_id)

    def set_status(self, text: str, is_active: bool = False):
        self.lbl_status.setText(text)
        color = COLOR_CYAN_SIGNAL if is_active else COLOR_ASH
        self.dot.setStyleSheet(f"color: {color}; font-size: 10px;")
