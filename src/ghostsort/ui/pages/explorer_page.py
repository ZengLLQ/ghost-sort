"""Internal indexed file browser and inspector."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QClipboard, QGuiApplication
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QSplitter,
    QTableView,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ghostsort.domain.models import FileRecord
from ghostsort.storage.repositories import FileRepository
from ghostsort.ui.theme import (
    COLOR_ABYSS,
    COLOR_ASH,
    COLOR_CLOUD,
    COLOR_CYAN_SIGNAL,
    COLOR_PURE,
    COLOR_STEEL,
    get_display_font,
    get_mono_font,
    get_ui_font,
)
from ghostsort.ui.widgets.action_button import GhostButton, PrimaryButton
from ghostsort.ui.widgets.file_table_model import FileTableModel, format_bytes
from ghostsort.ui.widgets.search_input import SearchInput
from ghostsort.ui.widgets.toast import Toast


class ExplorerPage(QWidget):
    """Searchable, filterable file inventory explorer with safe Windows integration."""

    def __init__(
        self,
        file_repo: FileRepository,
        on_send_to_review: Optional[Callable[[FileRecord], None]] = None,
        parent=None
    ):
        super().__init__(parent)
        self.file_repo = file_repo
        self.on_send_to_review = on_send_to_review

        self._init_ui()
        self.refresh()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(18)

        # Header
        v_title = QVBoxLayout()
        v_title.setSpacing(4)
        eyebrow = QLabel("INTERNAL INVENTORY BROWSER")
        eyebrow.setFont(get_mono_font(11, 500))
        eyebrow.setStyleSheet(f"color: {COLOR_CYAN_SIGNAL}; letter-spacing: 1.5px;")
        v_title.addWidget(eyebrow)

        headline = QLabel("File Explorer")
        headline.setFont(get_display_font(32, 300))
        headline.setStyleSheet(f"color: {COLOR_PURE};")
        v_title.addWidget(headline)

        main_layout.addLayout(v_title)

        # Filters Bar
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(12)

        self.search_box = SearchInput("Filter by file name or path...")
        self.search_box.textChanged.connect(self._apply_filters)
        filter_bar.addWidget(self.search_box, 2)

        lbl_cat = QLabel("Category:")
        lbl_cat.setFont(get_ui_font(13, 500))
        filter_bar.addWidget(lbl_cat)

        self.cb_category = QComboBox()
        self.cb_category.addItem("All Categories")
        self.cb_category.currentTextChanged.connect(self._apply_filters)
        filter_bar.addWidget(self.cb_category, 1)

        self.cb_status = QComboBox()
        self.cb_status.addItem("All Files")
        self.cb_status.addItem("Needs Review")
        self.cb_status.addItem("Duplicates Only")
        self.cb_status.currentTextChanged.connect(self._apply_filters)
        filter_bar.addWidget(self.cb_status, 1)

        main_layout.addLayout(filter_bar)

        # Splitter: Table on left, Details on right
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Table
        self.table_model = FileTableModel()
        self.table_view = QTableView()
        self.table_view.setModel(self.table_model)
        self.table_view.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table_view.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table_view.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table_view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table_view.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table_view.customContextMenuRequested.connect(self._show_context_menu)
        self.table_view.selectionModel().selectionChanged.connect(self._on_row_selected)

        splitter.addWidget(self.table_view)

        # Detail Panel
        detail_frame = QFrame()
        detail_frame.setObjectName("CardPanel")
        detail_layout = QVBoxLayout(detail_frame)
        detail_layout.setSpacing(12)

        lbl_detail_title = QLabel("File Details")
        lbl_detail_title.setFont(get_display_font(18, 300))
        lbl_detail_title.setStyleSheet(f"color: {COLOR_PURE};")
        detail_layout.addWidget(lbl_detail_title)

        self.txt_details = QTextEdit()
        self.txt_details.setReadOnly(True)
        self.txt_details.setFont(get_mono_font(12, 400))
        self.txt_details.setStyleSheet(f"""
            QTextEdit {{
                background-color: {COLOR_ABYSS};
                border: 1px solid {COLOR_STEEL};
                border-radius: 8px;
                color: {COLOR_CLOUD};
                padding: 10px;
            }}
        """)
        detail_layout.addWidget(self.txt_details)

        # Action Buttons
        btn_box = QHBoxLayout()
        self.btn_open_folder = GhostButton("Open Folder in Explorer")
        self.btn_open_folder.clicked.connect(self._open_in_windows_explorer)
        btn_box.addWidget(self.btn_open_folder)

        self.btn_copy_path = GhostButton("Copy Path")
        self.btn_copy_path.clicked.connect(self._copy_path_to_clipboard)
        btn_box.addWidget(self.btn_copy_path)

        detail_layout.addLayout(btn_box)

        splitter.addWidget(detail_frame)
        splitter.setSizes([650, 350])

        main_layout.addWidget(splitter)

    def refresh(self):
        """Populate categories dropdown and load file list."""
        cat_counts = self.file_repo.get_category_counts()
        curr_cat = self.cb_category.currentText()
        self.cb_category.blockSignals(True)
        self.cb_category.clear()
        self.cb_category.addItem("All Categories")
        for cat in sorted(cat_counts.keys()):
            self.cb_category.addItem(cat)
        if curr_cat in cat_counts:
            self.cb_category.setCurrentText(curr_cat)
        self.cb_category.blockSignals(False)

        self._apply_filters()

    def _apply_filters(self):
        query = self.search_box.text().strip()
        cat = self.cb_category.currentText()
        if cat == "All Categories":
            cat = None

        status = self.cb_status.currentText()
        needs_review = True if status == "Needs Review" else None
        is_dup = True if status == "Duplicates Only" else None

        files = self.file_repo.list_all(
            category=cat,
            search_query=query if query else None,
            needs_review=needs_review,
            is_duplicate=is_dup,
            limit=2000
        )
        self.table_model.set_files(files)

    def _on_row_selected(self):
        selected_indexes = self.table_view.selectionModel().selectedRows()
        if not selected_indexes:
            return

        rec = self.table_model.get_file(selected_indexes[0].row())
        if not rec:
            return

        lines = [
            f"FILE NAME:     {rec.name}",
            f"PATH:          {rec.path}",
            f"SIZE:          {format_bytes(rec.size_bytes)} ({rec.size_bytes:,} bytes)",
            f"CATEGORY:      {rec.category}",
            f"CONFIDENCE:    {int(rec.confidence * 100)}% ({rec.confidence_band})",
            f"MIME TYPE:     {rec.detected_mime}",
            f"SIG VERIFIED:  {rec.signature_verified}",
            f"MISMATCH:      {rec.mismatch_detected}",
            f"IS DUPLICATE:  {rec.is_duplicate}",
            f"SHA-256 HASH:  {rec.sha256_hash or 'Not calculated'}",
        ]

        if rec.extracted_text:
            lines.append("")
            lines.append("--- EXTRACTED CONTENT PREVIEW ---")
            lines.append(rec.extracted_text[:1000] + ("..." if len(rec.extracted_text) > 1000 else ""))

        self.txt_details.setPlainText("\n".join(lines))

    def _open_in_windows_explorer(self):
        selected_indexes = self.table_view.selectionModel().selectedRows()
        if not selected_indexes:
            return

        rec = self.table_model.get_file(selected_indexes[0].row())
        if rec and Path(rec.path).exists():
            # Use Windows explorer /select to highlight the exact file safely (non-blocking)
            norm = os.path.normpath(rec.path)
            subprocess.Popen(["explorer", f"/select,{norm}"])

    def _copy_path_to_clipboard(self):
        selected_indexes = self.table_view.selectionModel().selectedRows()
        if not selected_indexes:
            return

        rec = self.table_model.get_file(selected_indexes[0].row())
        if rec:
            clipboard = QGuiApplication.clipboard()
            clipboard.setText(rec.path)
            Toast("Path copied to clipboard!", parent=self)

    def _show_context_menu(self, pos):
        menu = QMenu(self)
        action_open = menu.addAction("Reveal in Windows Explorer")
        action_copy = menu.addAction("Copy Full Path")

        action = menu.exec(self.table_view.viewport().mapToGlobal(pos))
        if action == action_open:
            self._open_in_windows_explorer()
        elif action == action_copy:
            self._copy_path_to_clipboard()
