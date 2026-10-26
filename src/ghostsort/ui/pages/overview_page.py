"""Overview page presenting digital asset intelligence and inventory health."""
from __future__ import annotations

from datetime import datetime
from typing import Callable, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ghostsort.domain.enums import ConfidenceBand
from ghostsort.domain.models import ScanSession
from ghostsort.storage.repositories import (
    FileRepository,
    PlanRepository,
    SessionRepository,
)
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
    get_display_font,
    get_mono_font,
    get_ui_font,
)
from ghostsort.ui.widgets.action_button import GhostButton, PrimaryButton
from ghostsort.ui.widgets.file_table_model import format_bytes
from ghostsort.ui.widgets.stat_card import StatCard


class OverviewPage(QWidget):
    """Overview dashboard giving instant clarity on file distribution, health, and next steps."""

    def __init__(
        self,
        file_repo: FileRepository,
        session_repo: SessionRepository,
        plan_repo: PlanRepository,
        on_navigate: Callable[[str], None],
        parent=None
    ):
        super().__init__(parent)
        self.file_repo = file_repo
        self.session_repo = session_repo
        self.plan_repo = plan_repo
        self.on_navigate = on_navigate

        self._init_ui()
        self.refresh()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(40, 40, 40, 40)
        main_layout.setSpacing(24)

        # Header with Editorial Display Typography
        header_layout = QHBoxLayout()
        v_title = QVBoxLayout()
        v_title.setSpacing(4)

        lbl_eyebrow = QLabel("FILE INTELLIGENCE PLATFORM")
        lbl_eyebrow.setFont(get_mono_font(11, 500))
        lbl_eyebrow.setStyleSheet(f"color: {COLOR_IRIS_GLEAM}; letter-spacing: 1.5px;")
        v_title.addWidget(lbl_eyebrow)

        lbl_headline = QLabel("Digital Inventory & Health")
        lbl_headline.setFont(get_display_font(32, 300))
        lbl_headline.setStyleSheet(f"color: {COLOR_PURE};")
        v_title.addWidget(lbl_headline)

        lbl_sub = QLabel("Understand, verify, and organize your desktop ecosystem without blind automation.")
        lbl_sub.setFont(get_ui_font(14, 400))
        lbl_sub.setStyleSheet(f"color: {COLOR_ASH};")
        v_title.addWidget(lbl_sub)

        header_layout.addLayout(v_title)
        header_layout.addStretch()

        btn_scan = PrimaryButton("Scan a Folder →")
        btn_scan.clicked.connect(lambda: self.on_navigate("scan"))
        header_layout.addWidget(btn_scan)

        main_layout.addLayout(header_layout)

        # Stat Blocks Row
        self.stats_grid = QGridLayout()
        self.stats_grid.setSpacing(16)

        self.card_files = StatCard("TOTAL FILES", "0", "Indexed on system", accent_color=COLOR_CYAN_SIGNAL)
        self.card_size = StatCard("INDEXED STORAGE", "0 B", "Across approved roots", accent_color=COLOR_CLOUD)
        self.card_review = StatCard("NEEDS REVIEW", "0", "Low confidence or mismatch", accent_color=COLOR_ORCHID_BLOOM)
        self.card_dups = StatCard("REDUNDANT COPIES", "0", "Exact duplicate candidates", accent_color=COLOR_IRIS_GLEAM)

        self.stats_grid.addWidget(self.card_files, 0, 0)
        self.stats_grid.addWidget(self.card_size, 0, 1)
        self.stats_grid.addWidget(self.card_review, 0, 2)
        self.stats_grid.addWidget(self.card_dups, 0, 3)

        main_layout.addLayout(self.stats_grid)

        # Section: Recommended Next Actions & Quick Navigation
        actions_frame = QFrame()
        actions_frame.setObjectName("CardPanel")
        actions_layout = QVBoxLayout(actions_frame)
        actions_layout.setSpacing(14)

        lbl_actions_title = QLabel("Recommended Actions")
        lbl_actions_title.setFont(get_display_font(20, 300))
        lbl_actions_title.setStyleSheet(f"color: {COLOR_PURE};")
        actions_layout.addWidget(lbl_actions_title)

        self.lbl_recommendation = QLabel("No active scan records. Begin by scanning a working folder or downloads directory.")
        self.lbl_recommendation.setFont(get_ui_font(13, 400))
        self.lbl_recommendation.setStyleSheet(f"color: {COLOR_ASH};")
        actions_layout.addWidget(self.lbl_recommendation)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.btn_plan = GhostButton("Review & Generate Plan")
        self.btn_plan.clicked.connect(lambda: self.on_navigate("review"))
        btn_row.addWidget(self.btn_plan)

        self.btn_explore_dups = GhostButton("Inspect Duplicates")
        self.btn_explore_dups.clicked.connect(lambda: self.on_navigate("duplicates"))
        btn_row.addWidget(self.btn_explore_dups)

        self.btn_browse = GhostButton("Open File Explorer")
        self.btn_browse.clicked.connect(lambda: self.on_navigate("explorer"))
        btn_row.addWidget(self.btn_browse)

        btn_row.addStretch()
        actions_layout.addLayout(btn_row)

        main_layout.addWidget(actions_frame)

        # Recent Scan Session Summary
        self.session_frame = QFrame()
        self.session_frame.setObjectName("StatBlock")
        session_layout = QHBoxLayout(self.session_frame)

        self.lbl_session_info = QLabel("Last scan session: None")
        self.lbl_session_info.setFont(get_mono_font(12, 400))
        self.lbl_session_info.setStyleSheet(f"color: {COLOR_ASH};")
        session_layout.addWidget(self.lbl_session_info)

        session_layout.addStretch()

        self.btn_activity = GhostButton("View Activity Journal")
        self.btn_activity.clicked.connect(lambda: self.on_navigate("activity"))
        session_layout.addWidget(self.btn_activity)

        main_layout.addWidget(self.session_frame)
        main_layout.addStretch()

    def refresh(self):
        """Update metrics and session records from repositories."""
        count = self.file_repo.count_all()
        size_bytes = self.file_repo.get_total_size()
        needs_review = self.file_repo.count_all(needs_review=True)
        dup_groups = self.file_repo.get_duplicate_groups()

        self.card_files.set_value(f"{count:,}")
        self.card_size.set_value(format_bytes(size_bytes))
        self.card_review.set_value(f"{needs_review:,}")
        self.card_dups.set_value(f"{len(dup_groups):,}")

        # Update recommendation
        if count == 0:
            self.lbl_recommendation.setText("No active scan records. Select an unorganized folder (like Downloads) to begin.")
        elif needs_review > 0:
            self.lbl_recommendation.setText(f"{needs_review} files require review due to low confidence or signature mismatches.")
        elif len(dup_groups) > 0:
            total_savings = sum(g.potential_savings_bytes for g in dup_groups)
            self.lbl_recommendation.setText(f"Found {len(dup_groups)} duplicate clusters with {format_bytes(total_savings)} potential savings.")
        else:
            self.lbl_recommendation.setText("Inventory is healthy and verified. You may preview an organization plan at any time.")

        latest_session = self.session_repo.get_latest_session()
        if latest_session:
            dt = datetime.fromtimestamp(latest_session.started_at).strftime("%Y-%m-%d %H:%M:%S")
            roots_str = ", ".join(latest_session.root_paths)
            self.lbl_session_info.setText(
                f"LAST SCAN: {dt} | Scanned {latest_session.files_scanned} files across: {roots_str}"
            )
        else:
            self.lbl_session_info.setText("LAST SCAN: Never scanned")
