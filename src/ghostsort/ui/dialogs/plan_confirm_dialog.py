"""Confirmation dialog for approving file organization plans."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
)

from ghostsort.domain.models import OperationPlan
from ghostsort.ui.theme import (
    COLOR_ASH,
    COLOR_CLOUD,
    COLOR_CYAN_SIGNAL,
    COLOR_PURE,
    COLOR_VOID,
    get_display_font,
    get_ui_font,
)
from ghostsort.ui.widgets.action_button import GhostButton, PrimaryButton
from ghostsort.ui.widgets.file_table_model import format_bytes


class PlanConfirmDialog(QDialog):
    """Requires explicit user approval before executing filesystem operations."""

    def __init__(self, plan: OperationPlan, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Approve Organization Plan — GhostSort")
        self.setMinimumWidth(520)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(28, 28, 28, 28)

        # Title
        lbl_title = QLabel("Approve Operation Plan")
        lbl_title.setFont(get_display_font(22, 300))
        lbl_title.setStyleSheet(f"color: {COLOR_PURE};")
        layout.addWidget(lbl_title)

        # Explanation
        selected_count = plan.selected_count
        selected_bytes = plan.selected_bytes

        lbl_desc = QLabel(
            f"GhostSort will apply {selected_count} proposed file moves "
            f"affecting {format_bytes(selected_bytes)} of data.\n\n"
            f"Destination Root:\n{plan.destination_root}\n\n"
            f"Safety Policy: Source files will be verified before moving, and "
            f"collisions will be safely renamed. Original file dates will be preserved."
        )
        lbl_desc.setWordWrap(True)
        lbl_desc.setFont(get_ui_font(13, 400))
        lbl_desc.setStyleSheet(f"color: {COLOR_CLOUD}; line-height: 1.5;")
        layout.addWidget(lbl_desc)

        # Explicit consent checkbox
        self.chk_confirm = QCheckBox("I have reviewed these proposed operations and authorize GhostSort to proceed.")
        self.chk_confirm.setFont(get_ui_font(13, 500))
        self.chk_confirm.stateChanged.connect(self._toggle_btn)
        layout.addWidget(self.chk_confirm)

        layout.addSpacing(10)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_cancel = GhostButton("Cancel")
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)

        self.btn_approve = PrimaryButton("Apply Changes →")
        self.btn_approve.setEnabled(False)
        self.btn_approve.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_approve)

        layout.addLayout(btn_layout)

    def _toggle_btn(self, state):
        self.btn_approve.setEnabled(self.chk_confirm.isChecked())
