"""Search page supporting full-text, metadata, and local semantic intelligence."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ghostsort.application.search_service import SearchService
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
from ghostsort.ui.widgets.search_input import SearchInput


class SearchPage(QWidget):
    """Local multi-signal search interface with relevance explanations."""

    def __init__(self, search_service: SearchService, parent=None):
        super().__init__(parent)
        self.search_service = search_service
        self.results = []

        self._init_ui()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(18)

        # Header
        v_title = QVBoxLayout()
        v_title.setSpacing(4)
        eyebrow = QLabel("LOCAL RELEVANCE & CONTENT SEARCH")
        eyebrow.setFont(get_mono_font(11, 500))
        eyebrow.setStyleSheet(f"color: {COLOR_CYAN_SIGNAL}; letter-spacing: 1.5px;")
        v_title.addWidget(eyebrow)

        headline = QLabel("Search Files")
        headline.setFont(get_display_font(32, 300))
        headline.setStyleSheet(f"color: {COLOR_PURE};")
        v_title.addWidget(headline)

        desc = QLabel("Query filenames, extracted document text, EXIF attributes, and metadata. Fully local.")
        desc.setFont(get_ui_font(14, 400))
        desc.setStyleSheet(f"color: {COLOR_ASH};")
        v_title.addWidget(desc)

        main_layout.addLayout(v_title)

        # Search Query Bar
        query_bar = QHBoxLayout()
        query_bar.setSpacing(12)

        self.txt_query = SearchInput("e.g. calculus assignment, Q3 budget proposal, portrait raw...")
        self.txt_query.search_submitted.connect(self._execute_search)
        query_bar.addWidget(self.txt_query, 3)

        self.btn_search = PrimaryButton("Search →")
        self.btn_search.clicked.connect(self._execute_search)
        query_bar.addWidget(self.btn_search)

        main_layout.addLayout(query_bar)

        # Options Row
        opts_bar = QHBoxLayout()
        opts_bar.setSpacing(16)

        self.chk_semantic = QCheckBox("Enable semantic context ranking (local text & metadata analysis)")
        self.chk_semantic.setChecked(True)
        opts_bar.addWidget(self.chk_semantic)

        lbl_badge = QLabel("Privacy Guaranteed: Zero cloud transmission.")
        lbl_badge.setFont(get_mono_font(11, 400))
        lbl_badge.setStyleSheet(f"color: {COLOR_IRIS_GLEAM};")
        opts_bar.addWidget(lbl_badge)

        opts_bar.addStretch()
        main_layout.addLayout(opts_bar)

        # Splitter: Table of Results on left, Match Explanation on right
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Results Table
        self.table_results = QTableWidget(0, 4)
        self.table_results.setHorizontalHeaderLabels(["Score", "File Name", "Category", "Size"])
        self.table_results.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table_results.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table_results.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_results.itemSelectionChanged.connect(self._on_result_selected)
        splitter.addWidget(self.table_results)

        # Explanation Panel
        exp_frame = QFrame()
        exp_frame.setObjectName("CardPanel")
        exp_layout = QVBoxLayout(exp_frame)
        exp_layout.setSpacing(12)

        lbl_exp_title = QLabel("Relevance & Context")
        lbl_exp_title.setFont(get_display_font(18, 300))
        lbl_exp_title.setStyleSheet(f"color: {COLOR_PURE};")
        exp_layout.addWidget(lbl_exp_title)

        self.txt_explanation = QTextEdit()
        self.txt_explanation.setReadOnly(True)
        self.txt_explanation.setFont(get_mono_font(12, 400))
        self.txt_explanation.setStyleSheet(f"""
            QTextEdit {{
                background-color: {COLOR_ABYSS};
                border: 1px solid {COLOR_STEEL};
                border-radius: 8px;
                color: {COLOR_CLOUD};
                padding: 10px;
            }}
        """)
        exp_layout.addWidget(self.txt_explanation)

        self.btn_reveal = GhostButton("Reveal in Windows Explorer")
        self.btn_reveal.clicked.connect(self._reveal_file)
        exp_layout.addWidget(self.btn_reveal)

        splitter.addWidget(exp_frame)
        splitter.setSizes([650, 350])

        main_layout.addWidget(splitter)

    def _execute_search(self):
        query = self.txt_query.text().strip()
        self.results = self.search_service.query(
            text=query,
            semantic_mode=self.chk_semantic.isChecked(),
            limit=50
        )

        self.table_results.setRowCount(len(self.results))
        for r, res in enumerate(self.results):
            rec = res["record"]
            score_item = QTableWidgetItem(f"{res['score']:.1f}")
            score_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            score_item.setForeground(Qt.GlobalColor.cyan)

            name_item = QTableWidgetItem(rec.name)
            cat_item = QTableWidgetItem(rec.category)
            size_item = QTableWidgetItem(format_bytes(rec.size_bytes))
            size_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.table_results.setItem(r, 0, score_item)
            self.table_results.setItem(r, 1, name_item)
            self.table_results.setItem(r, 2, cat_item)
            self.table_results.setItem(r, 3, size_item)

        if self.results:
            self.table_results.selectRow(0)
        else:
            self.txt_explanation.setPlainText("No matching files found for this query.")

    def _on_result_selected(self):
        rows = self.table_results.selectionModel().selectedRows()
        if not rows:
            return

        res = self.results[rows[0].row()]
        rec = res["record"]

        lines = [
            f"FILE NAME:        {rec.name}",
            f"RELEVANCE SCORE:  {res['score']}",
            f"MATCH REASON:     {res['match_reason']}",
            f"PATH:             {rec.path}",
            f"CATEGORY:         {rec.category}",
            f"SIZE:             {format_bytes(rec.size_bytes)}",
            "",
            "--- EXTRACTED PREVIEW ---",
            (rec.extracted_text[:1200] + "...") if rec.extracted_text else "No extractable text content."
        ]
        self.txt_explanation.setPlainText("\n".join(lines))

    def _reveal_file(self):
        rows = self.table_results.selectionModel().selectedRows()
        if not rows:
            return

        rec = self.results[rows[0].row()]["record"]
        if Path(rec.path).exists():
            import os
            norm = os.path.normpath(rec.path)
            subprocess.Popen(["explorer", f"/select,{norm}"])
