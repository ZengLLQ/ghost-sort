"""Activity log, operations journal, and safe rollback page."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import List

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ghostsort.application.recovery_service import RecoveryService
from ghostsort.domain.enums import OperationStatus
from ghostsort.domain.models import OperationItem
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
from ghostsort.ui.widgets.action_button import GhostButton, PrimaryButton
from ghostsort.ui.widgets.file_table_model import format_bytes
from ghostsort.ui.widgets.toast import Toast


class ActivityPage(QWidget):
    """Operation history, audit trail, and safe operation rollback."""

    def __init__(self, recovery_service: RecoveryService, parent=None):
        super().__init__(parent)
        self.recovery_service = recovery_service
        self.operations: List[OperationItem] = []

        self._init_ui()
        self.refresh()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(18)

        # Header
        v_title = QVBoxLayout()
        v_title.setSpacing(4)
        eyebrow = QLabel("JOURNALED AUDIT TRAIL")
        eyebrow.setFont(get_mono_font(11, 500))
        eyebrow.setStyleSheet(f"color: {COLOR_IRIS_GLEAM}; letter-spacing: 1.5px;")
        v_title.addWidget(eyebrow)

        headline = QLabel("Activity & Recovery")
        headline.setFont(get_display_font(32, 300))
        headline.setStyleSheet(f"color: {COLOR_PURE};")
        v_title.addWidget(headline)

        desc = QLabel("Complete record of filesystem operations. Completed moves can be safely restored to their original locations.")
        desc.setFont(get_ui_font(14, 400))
        desc.setStyleSheet(f"color: {COLOR_ASH};")
        v_title.addWidget(desc)

        main_layout.addLayout(v_title)

        # Operations Table
        self.table_ops = QTableWidget(0, 5)
        self.table_ops.setHorizontalHeaderLabels(["Status", "File Name", "Type", "Original Location", "Current Destination"])
        self.table_ops.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table_ops.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table_ops.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.table_ops.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_ops.itemSelectionChanged.connect(self._on_op_selected)
        main_layout.addWidget(self.table_ops)

        # Bottom Bar: Recovery detail & Restore Button
        bottom_frame = QFrame()
        bottom_frame.setObjectName("StatBlock")
        b_layout = QHBoxLayout(bottom_frame)
        b_layout.setSpacing(16)

        self.lbl_recovery_status = QLabel("Select an operation above to verify rollback eligibility.")
        self.lbl_recovery_status.setFont(get_ui_font(13, 400))
        self.lbl_recovery_status.setStyleSheet(f"color: {COLOR_CLOUD};")
        b_layout.addWidget(self.lbl_recovery_status, 3)

        self.btn_undo = PrimaryButton("Restore File to Original Location →")
        self.btn_undo.setEnabled(False)
        self.btn_undo.clicked.connect(self._execute_rollback)
        b_layout.addWidget(self.btn_undo)

        main_layout.addWidget(bottom_frame)

    def refresh(self):
        """Reload operations from journal."""
        self.operations = self.recovery_service.list_recent_operations(limit=200)
        self.table_ops.setRowCount(len(self.operations))

        for r, op in enumerate(self.operations):
            status_item = QTableWidgetItem(op.status.value.upper())
            status_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if op.status == OperationStatus.COMPLETED:
                status_item.setForeground(Qt.GlobalColor.cyan)
            elif op.status == OperationStatus.RECOVERED:
                status_item.setForeground(Qt.GlobalColor.green)
            elif op.status == OperationStatus.FAILED:
                status_item.setForeground(Qt.GlobalColor.red)

            name_item = QTableWidgetItem(Path(op.source_path).name)
            type_item = QTableWidgetItem(op.operation_type.value.upper())
            type_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            src_item = QTableWidgetItem(op.source_path)
            dst_item = QTableWidgetItem(op.destination_path)

            self.table_ops.setItem(r, 0, status_item)
            self.table_ops.setItem(r, 1, name_item)
            self.table_ops.setItem(r, 2, type_item)
            self.table_ops.setItem(r, 3, src_item)
            self.table_ops.setItem(r, 4, dst_item)

    def _on_op_selected(self):
        rows = self.table_ops.selectionModel().selectedRows()
        if not rows:
            self.btn_undo.setEnabled(False)
            return

        op = self.operations[rows[0].row()]
        eligible, reason = self.recovery_service.check_eligibility(op)

        if eligible:
            self.lbl_recovery_status.setText(
                f"Eligible for rollback: Current destination file is stable. Original path is unoccupied."
            )
            self.btn_undo.setEnabled(True)
        else:
            self.lbl_recovery_status.setText(f"Rollback unavailable: {reason}")
            self.btn_undo.setEnabled(False)

    def _execute_rollback(self):
        rows = self.table_ops.selectionModel().selectedRows()
        if not rows:
            return

        op = self.operations[rows[0].row()]
        success = self.recovery_service.rollback(op)

        if success:
            Toast(f"Successfully restored '{Path(op.source_path).name}'!", parent=self)
            self.refresh()
        else:
            Toast(f"Rollback failed: {op.error_message}", parent=self)
            self.refresh()
