"""Scan configuration and progress page."""
from __future__ import annotations

from pathlib import Path
from typing import Callable, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from ghostsort.application.intelligence_service import IntelligenceService
from ghostsort.application.scan_service import ScanService
from ghostsort.application.settings_service import SettingsService
from ghostsort.domain.models import ScanSession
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
from ghostsort.ui.widgets.action_button import DangerButton, GhostButton, PrimaryButton
from ghostsort.workers.analysis_worker import AnalysisWorker
from ghostsort.workers.scan_worker import ScanWorker


class ScanPage(QWidget):
    """Scan root configuration, execution, and real-time stage monitoring."""

    def __init__(
        self,
        scan_service: ScanService,
        intelligence_service: IntelligenceService,
        settings_service: SettingsService,
        on_scan_completed: Callable[[], None],
        parent=None
    ):
        super().__init__(parent)
        self.scan_service = scan_service
        self.intelligence_service = intelligence_service
        self.settings_service = settings_service
        self.on_scan_completed = on_scan_completed

        self.scan_worker: Optional[ScanWorker] = None
        self.analysis_worker: Optional[AnalysisWorker] = None

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)

        # Header
        v_title = QVBoxLayout()
        v_title.setSpacing(4)
        eyebrow = QLabel("TARGET DISCOVERY")
        eyebrow.setFont(get_mono_font(11, 500))
        eyebrow.setStyleSheet(f"color: {COLOR_CYAN_SIGNAL}; letter-spacing: 1.5px;")
        v_title.addWidget(eyebrow)

        headline = QLabel("Scan & Inventory")
        headline.setFont(get_display_font(32, 300))
        headline.setStyleSheet(f"color: {COLOR_PURE};")
        v_title.addWidget(headline)

        desc = QLabel("Select directories to catalog. GhostSort will inspect metadata, verify magic bytes, and classify contents safely.")
        desc.setFont(get_ui_font(14, 400))
        desc.setStyleSheet(f"color: {COLOR_ASH};")
        v_title.addWidget(desc)

        layout.addLayout(v_title)

        # Config Panel
        config_frame = QFrame()
        config_frame.setObjectName("CardPanel")
        cfg_layout = QVBoxLayout(config_frame)
        cfg_layout.setSpacing(14)

        lbl_roots = QLabel("Target Folder Roots:")
        lbl_roots.setFont(get_ui_font(14, 600))
        cfg_layout.addWidget(lbl_roots)

        # Roots List
        self.list_roots = QListWidget()
        self.list_roots.setStyleSheet(f"""
            QListWidget {{
                background-color: {COLOR_ABYSS};
                border: 1px solid {COLOR_STEEL};
                border-radius: 8px;
                padding: 6px;
                color: {COLOR_CLOUD};
            }}
        """)
        self.list_roots.setMaximumHeight(120)
        cfg_layout.addWidget(self.list_roots)

        # Add/Remove Folder Buttons
        btn_box = QHBoxLayout()
        self.btn_add_folder = GhostButton("+ Add Folder to Scan")
        self.btn_add_folder.clicked.connect(self._select_folder)
        btn_box.addWidget(self.btn_add_folder)

        self.btn_remove_folder = GhostButton("Remove Selected")
        self.btn_remove_folder.clicked.connect(self._remove_folder)
        btn_box.addWidget(self.btn_remove_folder)

        btn_box.addStretch()
        cfg_layout.addLayout(btn_box)

        # Options
        opts_layout = QHBoxLayout()
        self.chk_recursive = QCheckBox("Scan subfolders recursively")
        self.chk_recursive.setChecked(True)
        opts_layout.addWidget(self.chk_recursive)

        self.chk_extract = QCheckBox("Extract document text & EXIF metadata")
        self.chk_extract.setChecked(True)
        opts_layout.addWidget(self.chk_extract)

        self.chk_dups = QCheckBox("Detect exact duplicate candidates")
        self.chk_dups.setChecked(True)
        opts_layout.addWidget(self.chk_dups)

        opts_layout.addStretch()
        cfg_layout.addLayout(opts_layout)

        # Exclusions field
        excl_box = QHBoxLayout()
        lbl_excl = QLabel("Exclude folder names:")
        lbl_excl.setFont(get_ui_font(13, 500))
        excl_box.addWidget(lbl_excl)

        self.txt_exclusions = QLineEdit(".git, node_modules, __pycache__, .venv, AppData")
        excl_box.addWidget(self.txt_exclusions)
        cfg_layout.addLayout(excl_box)

        layout.addWidget(config_frame)

        # Progress / Status Section
        self.status_frame = QFrame()
        self.status_frame.setObjectName("StatBlock")
        status_layout = QVBoxLayout(self.status_frame)
        status_layout.setSpacing(10)

        self.lbl_stage = QLabel("Ready to scan.")
        self.lbl_stage.setFont(get_ui_font(14, 500))
        self.lbl_stage.setStyleSheet(f"color: {COLOR_CLOUD};")
        status_layout.addWidget(self.lbl_stage)

        self.lbl_current_file = QLabel("No active operation.")
        self.lbl_current_file.setFont(get_mono_font(12, 400))
        self.lbl_current_file.setStyleSheet(f"color: {COLOR_ASH};")
        status_layout.addWidget(self.lbl_current_file)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        status_layout.addWidget(self.progress_bar)

        layout.addWidget(self.status_frame)

        # Action Buttons
        action_row = QHBoxLayout()
        action_row.addStretch()

        self.btn_cancel = DangerButton("Cancel Scan")
        self.btn_cancel.setEnabled(False)
        self.btn_cancel.clicked.connect(self._cancel_scan)
        action_row.addWidget(self.btn_cancel)

        self.btn_start = PrimaryButton("Start Scan →")
        self.btn_start.clicked.connect(self._start_scan)
        action_row.addWidget(self.btn_start)

        layout.addLayout(action_row)
        layout.addStretch()

    def _select_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Folder to Scan")
        if folder:
            resolved = str(Path(folder).resolve())
            # Avoid duplicates
            for i in range(self.list_roots.count()):
                if self.list_roots.item(i).text() == resolved:
                    return
            self.list_roots.addItem(resolved)

    def _remove_folder(self):
        row = self.list_roots.currentRow()
        if row >= 0:
            self.list_roots.takeItem(row)

    def _start_scan(self):
        if self.list_roots.count() == 0:
            self.lbl_stage.setText("Please add at least one folder root to scan.")
            return

        roots = [self.list_roots.item(i).text() for i in range(self.list_roots.count())]
        excluded = [e.strip() for e in self.txt_exclusions.text().split(",") if e.strip()]

        self.btn_start.setEnabled(False)
        self.btn_add_folder.setEnabled(False)
        self.btn_remove_folder.setEnabled(False)
        self.btn_cancel.setEnabled(True)

        self.lbl_stage.setText("Stage 1/2: Discovering and reading metadata...")
        self.progress_bar.setRange(0, 0) # Indeterminate while discovering

        self.scan_worker = ScanWorker(
            scan_service=self.scan_service,
            root_paths=roots,
            recursive=self.chk_recursive.isChecked(),
            excluded_folders=excluded
        )
        self.scan_worker.progress.connect(self._on_scan_progress)
        self.scan_worker.finished_session.connect(self._on_scan_finished)
        self.scan_worker.error.connect(self._on_error)
        self.scan_worker.start()

    def _on_scan_progress(self, count: int, current_file: str):
        self.lbl_stage.setText(f"Stage 1/2: Discovered {count:,} files...")
        self.lbl_current_file.setText(f"Inspecting: {current_file}")

    def _on_scan_finished(self, session: ScanSession):
        self.lbl_stage.setText(f"Stage 2/2: Verifying signatures, analyzing content & duplicates ({session.files_scanned} files)...")
        self.progress_bar.setRange(0, max(1, session.files_scanned))
        self.progress_bar.setValue(0)

        # Launch Analysis Worker
        self.analysis_worker = AnalysisWorker(
            intelligence_service=self.intelligence_service,
            run_duplicates=self.chk_dups.isChecked()
        )
        self.analysis_worker.progress.connect(self._on_analysis_progress)
        self.analysis_worker.finished.connect(self._on_all_finished)
        self.analysis_worker.error.connect(self._on_error)
        self.analysis_worker.start()

    def _on_analysis_progress(self, cur: int, total: int, file_name: str):
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(cur)
        self.lbl_stage.setText(f"Stage 2/2: Analyzing file {cur:,} of {total:,} ({int(cur/total*100)}%)")
        self.lbl_current_file.setText(f"Processing: {file_name}")

    def _on_all_finished(self):
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.lbl_stage.setText("Scan & Intelligence analysis complete!")
        self.lbl_current_file.setText("Inventory is up to date.")
        self.btn_start.setEnabled(True)
        self.btn_add_folder.setEnabled(True)
        self.btn_remove_folder.setEnabled(True)
        self.btn_cancel.setEnabled(False)

        self.on_scan_completed()

    def _cancel_scan(self):
        if self.scan_worker and self.scan_worker.isRunning():
            self.scan_worker.cancel()
        if self.analysis_worker and self.analysis_worker.isRunning():
            self.analysis_worker.cancel()

        self.lbl_stage.setText("Scan cancelled by user.")
        self.btn_start.setEnabled(True)
        self.btn_add_folder.setEnabled(True)
        self.btn_remove_folder.setEnabled(True)
        self.btn_cancel.setEnabled(False)

    def _on_error(self, err: str):
        self.lbl_stage.setText(f"Scan error: {err}")
        self.btn_start.setEnabled(True)
        self.btn_add_folder.setEnabled(True)
        self.btn_remove_folder.setEnabled(True)
        self.btn_cancel.setEnabled(False)
