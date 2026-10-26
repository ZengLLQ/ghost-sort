"""Conflict resolution modal dialog."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QHBoxLayout,
    QLabel,
    QRadioButton,
    QVBoxLayout,
)

from ghostsort.domain.enums import ConflictPolicy
from ghostsort.ui.theme import COLOR_CLOUD, COLOR_PURE, get_display_font, get_ui_font
from ghostsort.ui.widgets.action_button import GhostButton, PrimaryButton


class ConflictDialog(QDialog):
    """Modal for resolving path collisions on specific items."""

    def __init__(self, item_name: str, dest_path: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("File Conflict Detected — GhostSort")
        self.setMinimumWidth(480)
        self.selected_policy = ConflictPolicy.SUGGEST_NAME

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Destination Collision")
        title.setFont(get_display_font(20, 300))
        title.setStyleSheet(f"color: {COLOR_PURE};")
        layout.addWidget(title)

        info = QLabel(
            f"A file named '{item_name}' already exists at the proposed destination:\n{dest_path}\n\n"
            f"Choose how GhostSort should resolve this collision:"
        )
        info.setWordWrap(True)
        info.setFont(get_ui_font(13, 400))
        layout.addWidget(info)

        self.rb_rename = QRadioButton("Suggest unique name (e.g. filename (1).ext)")
        self.rb_rename.setChecked(True)
        self.rb_skip = QRadioButton("Skip this file (keep original in place)")

        layout.addWidget(self.rb_rename)
        layout.addWidget(self.rb_skip)

        btn_box = QHBoxLayout()
        btn_box.addStretch()

        btn_cancel = GhostButton("Cancel")
        btn_cancel.clicked.connect(self.reject)
        btn_box.addWidget(btn_cancel)

        btn_ok = PrimaryButton("Apply Resolution →")
        btn_ok.clicked.connect(self._save_and_accept)
        btn_box.addWidget(btn_ok)

        layout.addLayout(btn_box)

    def _save_and_accept(self):
        if self.rb_rename.isChecked():
            self.selected_policy = ConflictPolicy.SUGGEST_NAME
        else:
            self.selected_policy = ConflictPolicy.SKIP
        self.accept()
