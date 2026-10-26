"""Qt background worker for content extraction, classification, and duplicate detection."""
from __future__ import annotations

from PySide6.QtCore import QThread, Signal

from ghostsort.application.intelligence_service import IntelligenceService


class AnalysisWorker(QThread):
    """Executes heavy classification and duplicate analysis off the UI thread."""

    progress = Signal(int, int, str)   # (current, total, file_name)
    duplicate_progress = Signal(int, int) # (processed, total_candidates)
    finished = Signal()
    error = Signal(str)

    def __init__(
        self,
        intelligence_service: IntelligenceService,
        run_duplicates: bool = True,
        parent=None
    ):
        super().__init__(parent)
        self.intelligence_service = intelligence_service
        self.run_duplicates = run_duplicates
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            # Stage 1: Classification & content extraction
            self.intelligence_service.analyze_inventory(
                progress_callback=lambda cur, tot, name: self.progress.emit(cur, tot, name),
                cancel_check=lambda: self._is_cancelled
            )

            # Stage 2: Duplicate detection
            if self.run_duplicates and not self._is_cancelled:
                self.intelligence_service.find_duplicates(
                    progress_callback=lambda cur, tot: self.duplicate_progress.emit(cur, tot),
                    cancel_check=lambda: self._is_cancelled
                )

            self.finished.emit()
        except Exception as ex:
            self.error.emit(str(ex))
