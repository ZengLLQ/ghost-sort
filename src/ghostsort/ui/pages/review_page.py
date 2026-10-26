"""Review & Organize page — the primary planning and execution workflow."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, List, Optional

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QProgressBar,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from ghostsort.application.execution_service import ExecutionService
from ghostsort.application.planning_service import PlanningService
from ghostsort.domain.enums import OperationStatus
from ghostsort.domain.models import OperationItem, OperationPlan
from ghostsort.storage.repositories import PlanRepository
from ghostsort.ui.dialogs.plan_confirm_dialog import PlanConfirmDialog
from ghostsort.ui.theme import (
    COLOR_ABYSS,
    COLOR_ASH,
    COLOR_CLOUD,
    COLOR_CYAN_SIGNAL,
    COLOR_GRAPHITE,
    COLOR_IRIS_GLEAM,
    COLOR_ORCHID_BLOOM,
    COLOR_PURE,
    COLOR_STEEL,
    COLOR_VOID,
    get_display_font,
    get_mono_font,
    get_ui_font,
)
from ghostsort.ui.widgets.action_button import GhostButton, PrimaryButton
from ghostsort.ui.widgets.file_table_model import format_bytes
from ghostsort.ui.widgets.toast import Toast
from ghostsort.workers.execution_worker import ExecutionWorker


class PlanTableModel(QAbstractTableModel):
    """Table model representing proposed OperationItems in a plan."""

    COLUMNS = [
        "Select",
        "Source File",
        "Destination Path",
        "Category",
        "Size",
        "Status",
        "Conflict Note",
    ]

    def __init__(self, items: Optional[List[OperationItem]] = None, parent=None):
        super().__init__(parent)
        self._items: List[OperationItem] = items or []

    def rowCount(self, parent=QModelIndex()) -> int:
        return len(self._items)

    def columnCount(self, parent=QModelIndex()) -> int:
        return len(self.COLUMNS)

    def headerData(self, section: int, orientation: Qt.Orientation, role=Qt.ItemDataRole.DisplayRole) -> Any:
        if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole:
            return self.COLUMNS[section]
        return None

    def flags(self, index: QModelIndex) -> Qt.ItemFlags:
        if not index.isValid():
            return Qt.ItemFlag.NoItemFlags
        if index.column() == 0:
            return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsSelectable
        if index.column() == 2:
            return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable | Qt.ItemFlag.ItemIsSelectable
        return Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable

    def data(self, index: QModelIndex, role=Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid() or not (0 <= index.row() < len(self._items)):
            return None

        item = self._items[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.CheckStateRole and col == 0:
            return Qt.CheckState.Checked if item.selected else Qt.CheckState.Unchecked

        if role == Qt.ItemDataRole.DisplayRole or role == Qt.ItemDataRole.EditRole:
            if col == 0:
                return ""
            elif col == 1:
                return Path(item.source_path).name
            elif col == 2:
                return item.destination_path
            elif col == 3:
                return item.category
            elif col == 4:
                return format_bytes(item.file_size)
            elif col == 5:
                return item.status.value.upper()
            elif col == 6:
                return item.error_message or "Safe"

        elif role == Qt.ItemDataRole.ForegroundRole:
            if col == 5:
                if item.status == OperationStatus.COMPLETED:
                    return QColor(COLOR_CYAN_SIGNAL)
                elif item.status == OperationStatus.VALIDATED:
                    return QColor(COLOR_IRIS_GLEAM)
                elif item.status == OperationStatus.FAILED:
                    return QColor("#ff6b6b")
                return QColor(COLOR_ASH)
            elif col == 6:
                if item.error_message and "collision" in item.error_message.lower():
                    return QColor(COLOR_ORCHID_BLOOM)
                elif item.error_message:
                    return QColor("#ff6b6b")
                return QColor(COLOR_ASH)

        return None

    def setData(self, index: QModelIndex, value: Any, role=Qt.ItemDataRole.EditRole) -> bool:
        if not index.isValid() or not (0 <= index.row() < len(self._items)):
            return False

        item = self._items[index.row()]
        col = index.column()

        if role == Qt.ItemDataRole.CheckStateRole and col == 0:
            item.selected = (value == Qt.CheckState.Checked.value or value == True)
            self.dataChanged.emit(index, index, [Qt.ItemDataRole.CheckStateRole])
            return True

        if role == Qt.ItemDataRole.EditRole and col == 2:
            item.destination_path = str(value)
            self.dataChanged.emit(index, index, [Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole])
            return True

        return False

    def set_items(self, items: List[OperationItem]):
        self.beginResetModel()
        self._items = items
        self.endResetModel()

    def get_items(self) -> List[OperationItem]:
        return self._items


class ReviewPage(QWidget):
    """Review proposed actions, edit destinations, validate boundaries, and apply changes."""

    def __init__(
        self,
        planning_service: PlanningService,
        execution_service: ExecutionService,
        plan_repo: PlanRepository,
        on_execution_completed: Callable[[], None],
        parent=None
    ):
        super().__init__(parent)
        self.planning_service = planning_service
        self.execution_service = execution_service
        self.plan_repo = plan_repo
        self.on_execution_completed = on_execution_completed

        self.current_plan: Optional[OperationPlan] = None
        self.exec_worker: Optional[ExecutionWorker] = None

        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(18)

        # Header
        v_title = QVBoxLayout()
        v_title.setSpacing(4)
        eyebrow = QLabel("EXPLICIT APPROVAL WORKFLOW")
        eyebrow.setFont(get_mono_font(11, 500))
        eyebrow.setStyleSheet(f"color: {COLOR_IRIS_GLEAM}; letter-spacing: 1.5px;")
        v_title.addWidget(eyebrow)

        headline = QLabel("Review & Organize")
        headline.setFont(get_display_font(32, 300))
        headline.setStyleSheet(f"color: {COLOR_PURE};")
        v_title.addWidget(headline)

        desc = QLabel("Inspect proposed moves before execution. You can deselect items, edit destinations, and revalidate.")
        desc.setFont(get_ui_font(14, 400))
        desc.setStyleSheet(f"color: {COLOR_ASH};")
        v_title.addWidget(desc)

        main_layout.addLayout(v_title)

        # Destination Selection Frame
        dest_frame = QFrame()
        dest_frame.setObjectName("CardPanel")
        dest_layout = QHBoxLayout(dest_frame)
        dest_layout.setSpacing(12)

        lbl_target = QLabel("Destination Root:")
        lbl_target.setFont(get_ui_font(13, 600))
        dest_layout.addWidget(lbl_target)

        self.txt_dest_root = QLineEdit()
        self.txt_dest_root.setPlaceholderText("Select base directory where organized folders will be created...")
        dest_layout.addWidget(self.txt_dest_root, 3)

        self.btn_browse_dest = GhostButton("Choose Destination...")
        self.btn_browse_dest.clicked.connect(self._choose_destination)
        dest_layout.addWidget(self.btn_browse_dest)

        self.btn_generate = PrimaryButton("Generate Plan →")
        self.btn_generate.clicked.connect(self._generate_plan)
        dest_layout.addWidget(self.btn_generate)

        main_layout.addWidget(dest_frame)

        # Status Summary Bar
        self.summary_frame = QFrame()
        self.summary_frame.setObjectName("StatBlock")
        sum_layout = QHBoxLayout(self.summary_frame)

        self.lbl_plan_summary = QLabel("No plan generated yet. Select a destination root above and click 'Generate Plan'.")
        self.lbl_plan_summary.setFont(get_mono_font(12, 400))
        self.lbl_plan_summary.setStyleSheet(f"color: {COLOR_CLOUD};")
        sum_layout.addWidget(self.lbl_plan_summary)

        sum_layout.addStretch()

        self.btn_revalidate = GhostButton("Revalidate Plan")
        self.btn_revalidate.setEnabled(False)
        self.btn_revalidate.clicked.connect(self._revalidate_plan)
        sum_layout.addWidget(self.btn_revalidate)

        main_layout.addWidget(self.summary_frame)

        # Table of Operations
        self.plan_model = PlanTableModel()
        self.table_view = QTableView()
        self.table_view.setModel(self.plan_model)
        self.table_view.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table_view.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table_view.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table_view.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table_view.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        self.table_view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)

        main_layout.addWidget(self.table_view)

        # Progress bar (for execution)
        self.exec_progress = QProgressBar()
        self.exec_progress.setVisible(False)
        main_layout.addWidget(self.exec_progress)

        # Action Execution Bar
        action_bar = QHBoxLayout()
        action_bar.addStretch()

        self.btn_apply = PrimaryButton("Apply Selected Changes →")
        self.btn_apply.setEnabled(False)
        self.btn_apply.clicked.connect(self._open_confirm_dialog)
        action_bar.addWidget(self.btn_apply)

        main_layout.addLayout(action_bar)

    def _choose_destination(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Destination Organization Root")
        if folder:
            self.txt_dest_root.setText(str(Path(folder).resolve()))

    def _generate_plan(self):
        dest_root = self.txt_dest_root.text().strip()
        if not dest_root:
            Toast("Please select a valid destination root directory.", parent=self)
            return

        plan = self.planning_service.create_plan(destination_root=dest_root)
        self.current_plan = plan
        self.plan_model.set_items(plan.items)

        self.lbl_plan_summary.setText(
            f"PLAN: {plan.selected_count} proposed moves | Total: {format_bytes(plan.selected_bytes)} | "
            f"Collisions Resolved: {plan.conflict_count} | Validation: {'VALIDATED' if plan.validated else 'NEEDS CHECK'}"
        )
        self.btn_revalidate.setEnabled(True)
        self.btn_apply.setEnabled(plan.selected_count > 0 and plan.validated)

    def _revalidate_plan(self):
        if not self.current_plan:
            return

        self.planning_service.validate_plan(self.current_plan)
        self.plan_model.set_items(self.current_plan.items)
        self.lbl_plan_summary.setText(
            f"PLAN: {self.current_plan.selected_count} moves | "
            f"Validation: {'VALIDATED' if self.current_plan.validated else 'ISSUES DETECTED'}"
        )
        self.btn_apply.setEnabled(self.current_plan.selected_count > 0 and self.current_plan.validated)
        Toast("Plan revalidation complete.", parent=self)

    def _open_confirm_dialog(self):
        if not self.current_plan:
            return

        dialog = PlanConfirmDialog(self.current_plan, parent=self)
        if dialog.exec():
            self._execute_plan()

    def _execute_plan(self):
        if not self.current_plan:
            return

        self.btn_apply.setEnabled(False)
        self.btn_revalidate.setEnabled(False)
        self.exec_progress.setVisible(True)
        self.exec_progress.setRange(0, self.current_plan.selected_count)
        self.exec_progress.setValue(0)

        self.exec_worker = ExecutionWorker(self.execution_service, self.current_plan)
        self.exec_worker.progress.connect(self._on_exec_progress)
        self.exec_worker.finished.connect(self._on_exec_finished)
        self.exec_worker.start()

    def _on_exec_progress(self, cur: int, total: int, dst: str):
        self.exec_progress.setValue(cur)
        self.lbl_plan_summary.setText(f"Applying changes: {cur} of {total} ({Path(dst).name})")

    def _on_exec_finished(self, count: int):
        self.exec_progress.setVisible(False)
        self.lbl_plan_summary.setText(f"Plan executed successfully! {count} files organized.")
        Toast(f"Completed {count} file operations.", parent=self)
        self.on_execution_completed()
