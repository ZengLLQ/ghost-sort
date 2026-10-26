"""Intelligence insights, evidence inspection, and classification pipeline page."""
from __future__ import annotations

import json
from typing import Callable, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QSplitter,
    QTableView,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ghostsort.domain.models import FileRecord
from ghostsort.storage.repositories import FileRepository, RuleRepository
from ghostsort.ui.dialogs.rule_editor_dialog import RuleEditorDialog
from ghostsort.ui.theme import (
    COLOR_ABYSS,
    COLOR_ASH,
    COLOR_CLOUD,
    COLOR_CYAN_SIGNAL,
    COLOR_IRIS_GLEAM,
    COLOR_ORCHID_BLOOM,
    COLOR_PURE,
    COLOR_STEEL,
    get_display_font,
    get_mono_font,
    get_ui_font,
)
from ghostsort.ui.widgets.action_button import GhostButton, PrimaryButton
from ghostsort.ui.widgets.file_table_model import FileTableModel
from ghostsort.ui.widgets.stat_card import StatCard


class IntelligencePage(QWidget):
    """Deep inspection of classification signals, evidence, confidence, and rule triggers."""

    def __init__(
        self,
        file_repo: FileRepository,
        rule_repo: RuleRepository,
        on_navigate: Callable[[str], None],
        parent=None
    ):
        super().__init__(parent)
        self.file_repo = file_repo
        self.rule_repo = rule_repo
        self.on_navigate = on_navigate

        self._init_ui()
        self.refresh()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(20)

        # Header
        v_title = QVBoxLayout()
        v_title.setSpacing(4)
        eyebrow = QLabel("EXPLAINABLE AI & RULES ENGINE")
        eyebrow.setFont(get_mono_font(11, 500))
        eyebrow.setStyleSheet(f"color: {COLOR_IRIS_GLEAM}; letter-spacing: 1.5px;")
        v_title.addWidget(eyebrow)

        headline = QLabel("Intelligence & Evidence")
        headline.setFont(get_display_font(32, 300))
        headline.setStyleSheet(f"color: {COLOR_PURE};")
        v_title.addWidget(headline)

        desc = QLabel("Every categorization is grounded in verifiable evidence: magic bytes, text semantics, EXIF, and rules.")
        desc.setFont(get_ui_font(14, 400))
        desc.setStyleSheet(f"color: {COLOR_ASH};")
        v_title.addWidget(desc)

        main_layout.addLayout(v_title)

        # Stat cards
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(16)

        self.card_categories = StatCard("ACTIVE CATEGORIES", "0", "Identified in inventory", accent_color=COLOR_IRIS_GLEAM)
        self.card_high_conf = StatCard("HIGH CONFIDENCE", "0", "Safe for auto-organizing", accent_color=COLOR_CYAN_SIGNAL)
        self.card_mismatch = StatCard("SIGNATURE MISMATCHES", "0", "Extension vs Header Conflict", accent_color=COLOR_ORCHID_BLOOM)

        stats_layout.addWidget(self.card_categories)
        stats_layout.addWidget(self.card_high_conf)
        stats_layout.addWidget(self.card_mismatch)
        main_layout.addLayout(stats_layout)

        # Splitter: File list on left, Evidence inspector on right
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left panel: Files table
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)

        lbl_files = QLabel("Classified Files:")
        lbl_files.setFont(get_ui_font(13, 600))
        left_layout.addWidget(lbl_files)

        self.table_model = FileTableModel()
        self.table_view = QTableView()
        self.table_view.setModel(self.table_model)
        self.table_view.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table_view.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table_view.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table_view.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table_view.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table_view.selectionModel().selectionChanged.connect(self._on_file_selected)

        left_layout.addWidget(self.table_view)
        splitter.addWidget(left_widget)

        # Right panel: Evidence inspector
        right_frame = QFrame()
        right_frame.setObjectName("CardPanel")
        right_layout = QVBoxLayout(right_frame)
        right_layout.setSpacing(12)

        lbl_insp = QLabel("Evidence Inspector")
        lbl_insp.setFont(get_display_font(18, 300))
        lbl_insp.setStyleSheet(f"color: {COLOR_PURE};")
        right_layout.addWidget(lbl_insp)

        self.lbl_selected_file = QLabel("Select a file on the left to inspect its classification signals.")
        self.lbl_selected_file.setFont(get_ui_font(13, 500))
        self.lbl_selected_file.setStyleSheet(f"color: {COLOR_ASH};")
        self.lbl_selected_file.setWordWrap(True)
        right_layout.addWidget(self.lbl_selected_file)

        self.txt_evidence = QTextEdit()
        self.txt_evidence.setReadOnly(True)
        self.txt_evidence.setFont(get_mono_font(12, 400))
        self.txt_evidence.setStyleSheet(f"""
            QTextEdit {{
                background-color: {COLOR_ABYSS};
                border: 1px solid {COLOR_STEEL};
                border-radius: 8px;
                color: {COLOR_CLOUD};
                padding: 10px;
            }}
        """)
        right_layout.addWidget(self.txt_evidence)

        # Action bar in right panel
        btn_rules = GhostButton("Manage Organization Rules...")
        btn_rules.clicked.connect(self._open_rules_dialog)
        right_layout.addWidget(btn_rules)

        splitter.addWidget(right_frame)
        splitter.setSizes([600, 400])

        main_layout.addWidget(splitter)

    def refresh(self):
        """Reload statistics and table files."""
        files = self.file_repo.list_all(limit=1000)
        self.table_model.set_files(files)

        categories = self.file_repo.get_category_counts()
        high_conf = sum(1 for f in files if f.confidence >= 0.85)
        mismatches = sum(1 for f in files if f.mismatch_detected)

        self.card_categories.set_value(str(len(categories)))
        self.card_high_conf.set_value(f"{high_conf:,}")
        self.card_mismatch.set_value(f"{mismatches:,}")

    def _on_file_selected(self):
        selected_indexes = self.table_view.selectionModel().selectedRows()
        if not selected_indexes:
            return

        row = selected_indexes[0].row()
        file_rec = self.table_model.get_file(row)
        if not file_rec:
            return

        self.lbl_selected_file.setText(f"{file_rec.name}\nProposed Category: {file_rec.category}")

        classification = file_rec.get_classification()
        if classification:
            lines = [
                f"CATEGORY:    {classification.category}",
                f"CONFIDENCE:  {int(classification.confidence * 100)}% ({classification.band.value})",
                f"METHOD:      {classification.method}",
                f"REVIEW REQ:  {classification.requires_review}",
                "",
                "--- EVIDENCE TRAIL ---"
            ]
            for ev in classification.evidence:
                lines.append(f"• [{ev.source.upper()}] (weight {ev.weight:+.2f})")
                lines.append(f"  Signal: {ev.signal}")
                lines.append(f"  Reason: {ev.description}")
                lines.append("")

            # Metadata details if available
            meta = file_rec.get_metadata()
            if meta:
                lines.append("--- EXTRACTED METADATA ---")
                for k, v in meta.items():
                    lines.append(f"{k}: {v}")

            self.txt_evidence.setPlainText("\n".join(lines))
        else:
            self.txt_evidence.setPlainText("No detailed classification evidence logged.")

    def _open_rules_dialog(self):
        dialog = RuleEditorDialog(parent=self)
        if dialog.exec():
            if dialog.rule:
                self.rule_repo.save_rule(dialog.rule)
                self.refresh()
