"""Duplicate file groups and redundant storage inspection page."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ghostsort.domain.models import DuplicateGroup
from ghostsort.storage.repositories import FileRepository
from ghostsort.ui.theme import (
    COLOR_ABYSS,
    COLOR_ASH,
    COLOR_CLOUD,
    COLOR_CYAN_SIGNAL,
    COLOR_IRIS_GLEAM,
    COLOR_ORCHID_BLOOM,
    COLOR_PALE_IRIS,
    COLOR_PURE,
    COLOR_STEEL,
    get_display_font,
    get_mono_font,
    get_ui_font,
)
from ghostsort.ui.widgets.action_button import GhostButton
from ghostsort.ui.widgets.file_table_model import format_bytes
from ghostsort.ui.widgets.stat_card import StatCard


class DuplicatesPage(QWidget):
    """Inspects verified exact duplicate clusters and redundant storage savings."""

    def __init__(
        self,
        file_repo: FileRepository,
        on_navigate: Callable[[str], None],
        parent=None
    ):
        super().__init__(parent)
        self.file_repo = file_repo
        self.on_navigate = on_navigate
        self.groups: List[DuplicateGroup] = []

        self._init_ui()
        self.refresh()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(20)

        # Header
        v_title = QVBoxLayout()
        v_title.setSpacing(4)
        eyebrow = QLabel("EXACT CONTENT DEDUPLICATION")
        eyebrow.setFont(get_mono_font(11, 500))
        eyebrow.setStyleSheet(f"color: {COLOR_PALE_IRIS}; letter-spacing: 1.5px;")
        v_title.addWidget(eyebrow)

        headline = QLabel("Duplicate Clusters")
        headline.setFont(get_display_font(32, 300))
        headline.setStyleSheet(f"color: {COLOR_PURE};")
        v_title.addWidget(headline)

        desc = QLabel("Verified with full streaming SHA-256. Zero auto-deletion: GhostSort surfaces redundant copies for informed decision-making.")
        desc.setFont(get_ui_font(14, 400))
        desc.setStyleSheet(f"color: {COLOR_ASH};")
        v_title.addWidget(desc)

        main_layout.addLayout(v_title)

        # Stat cards
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(16)

        self.card_clusters = StatCard("DUPLICATE CLUSTERS", "0", "Exact hash matches", accent_color=COLOR_PALE_IRIS)
        self.card_savings = StatCard("POTENTIAL SAVINGS", "0 B", "Calculated as (N - 1) × Size", accent_color=COLOR_CYAN_SIGNAL)
        self.card_files = StatCard("TOTAL COPIES", "0", "Redundant file instances", accent_color=COLOR_ORCHID_BLOOM)

        stats_layout.addWidget(self.card_clusters)
        stats_layout.addWidget(self.card_savings)
        stats_layout.addWidget(self.card_files)
        main_layout.addLayout(stats_layout)

        # Splitter: Clusters list on left, file copies comparison on right
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Cluster List
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)

        lbl_clusters = QLabel("Matching Clusters:")
        lbl_clusters.setFont(get_ui_font(13, 600))
        left_layout.addWidget(lbl_clusters)

        self.list_clusters = QListWidget()
        self.list_clusters.setStyleSheet(f"""
            QListWidget {{
                background-color: {COLOR_ABYSS};
                border: 1px solid {COLOR_STEEL};
                border-radius: 8px;
                color: {COLOR_CLOUD};
                padding: 6px;
            }}
            QListWidget::item {{
                padding: 10px;
                border-bottom: 1px solid #1a1b1c;
            }}
            QListWidget::item:selected {{
                background-color: #242630;
                color: {COLOR_PURE};
            }}
        """)
        self.list_clusters.currentRowChanged.connect(self._on_cluster_selected)
        left_layout.addWidget(self.list_clusters)

        splitter.addWidget(left_widget)

        # Right: Cluster Comparison Details
        right_frame = QFrame()
        right_frame.setObjectName("CardPanel")
        right_layout = QVBoxLayout(right_frame)
        right_layout.setSpacing(12)

        self.lbl_cluster_title = QLabel("Select a duplicate cluster to view copies.")
        self.lbl_cluster_title.setFont(get_display_font(18, 300))
        self.lbl_cluster_title.setStyleSheet(f"color: {COLOR_PURE};")
        right_layout.addWidget(self.lbl_cluster_title)

        self.lbl_suggestion = QLabel("")
        self.lbl_suggestion.setFont(get_mono_font(12, 400))
        self.lbl_suggestion.setStyleSheet(f"color: {COLOR_CYAN_SIGNAL};")
        self.lbl_suggestion.setWordWrap(True)
        right_layout.addWidget(self.lbl_suggestion)

        # Table of files in selected cluster
        self.table_copies = QTableWidget(0, 4)
        self.table_copies.setHorizontalHeaderLabels(["Copy Status", "File Name", "Size", "Path"])
        self.table_copies.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table_copies.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.table_copies.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        right_layout.addWidget(self.table_copies)

        splitter.addWidget(right_frame)
        splitter.setSizes([350, 650])

        main_layout.addWidget(splitter)

    def refresh(self):
        """Load duplicate groups from repository."""
        self.groups = self.file_repo.get_duplicate_groups()

        self.card_clusters.set_value(str(len(self.groups)))
        total_savings = sum(g.potential_savings_bytes for g in self.groups)
        self.card_savings.set_value(format_bytes(total_savings))
        total_copies = sum(len(g.files) for g in self.groups)
        self.card_files.set_value(str(total_copies))

        self.list_clusters.clear()
        for g in self.groups:
            first_name = g.files[0].name if g.files else "Group"
            item_text = f"{first_name} ({len(g.files)} copies)\n{format_bytes(g.file_size)} each · SHA-256: {g.sha256_hash[:10]}..."
            self.list_clusters.addItem(item_text)

        if self.groups:
            self.list_clusters.setCurrentRow(0)

    def _on_cluster_selected(self, row: int):
        if not (0 <= row < len(self.groups)):
            return

        group = self.groups[row]
        first_name = group.files[0].name if group.files else "Cluster"
        self.lbl_cluster_title.setText(f"{first_name} — {len(group.files)} Identical Copies")
        self.lbl_suggestion.setText(f"RECOMMENDATION: {group.suggestion_reason}")

        self.table_copies.setRowCount(len(group.files))
        for r, f in enumerate(group.files):
            is_preferred = (f.id == group.preferred_file_id)
            status_item = QTableWidgetItem("★ Preferred Original" if is_preferred else "Redundant Copy")
            if is_preferred:
                status_item.setForeground(Qt.GlobalColor.cyan)

            name_item = QTableWidgetItem(f.name)
            size_item = QTableWidgetItem(format_bytes(f.size_bytes))
            path_item = QTableWidgetItem(f.path)

            self.table_copies.setItem(r, 0, status_item)
            self.table_copies.setItem(r, 1, name_item)
            self.table_copies.setItem(r, 2, size_item)
            self.table_copies.setItem(r, 3, path_item)
