"""Qt background worker for recursive folder scanning."""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import QThread, Signal

from ghostsort.application.scan_service import ScanService
from ghostsort.domain.models import ScanSession


class ScanWorker(QThread):
    """Executes file inventory scan off the Qt main UI thread."""

    progress = Signal(int, str)       # (files_count, current_filename)
    finished_session = Signal(object) # ScanSession
    error = Signal(str)

    def __init__(
        self,
        scan_service: ScanService,
        root_paths: List[str | Path],
        recursive: bool = True,
        follow_symlinks: bool = False,
        excluded_folders: Optional[List[str]] = None,
        excluded_extensions: Optional[List[str]] = None,
        parent=None
    ):
        super().__init__(parent)
        self.scan_service = scan_service
        self.root_paths = root_paths
        self.recursive = recursive
        self.follow_symlinks = follow_symlinks
        self.excluded_folders = excluded_folders
        self.excluded_extensions = excluded_extensions
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            session = self.scan_service.run_scan(
                root_paths=self.root_paths,
                recursive=self.recursive,
                follow_symlinks=self.follow_symlinks,
                excluded_folders=self.excluded_folders,
                excluded_extensions=self.excluded_extensions,
                progress_callback=lambda count, fname: self.progress.emit(count, fname),
                cancel_check=lambda: self._is_cancelled
            )
            self.finished_session.emit(session)
        except Exception as ex:
            self.error.emit(str(ex))
