"""Qt background worker for executing organization plans safely."""
from __future__ import annotations

from PySide6.QtCore import QThread, Signal

from ghostsort.application.execution_service import ExecutionService
from ghostsort.domain.models import OperationPlan


class ExecutionWorker(QThread):
    """Executes validated operation plans off the UI thread."""

    progress = Signal(int, int, str)   # (current, total, dest_path)
    finished = Signal(int)             # success_count
    error = Signal(str)

    def __init__(
        self,
        execution_service: ExecutionService,
        plan: OperationPlan,
        parent=None
    ):
        super().__init__(parent)
        self.execution_service = execution_service
        self.plan = plan
        self._is_cancelled = False

    def cancel(self):
        self._is_cancelled = True

    def run(self):
        try:
            successes = self.execution_service.execute_plan(
                plan=self.plan,
                progress_callback=lambda cur, tot, dst: self.progress.emit(cur, tot, dst),
                cancel_check=lambda: self._is_cancelled
            )
            self.finished.emit(successes)
        except Exception as ex:
            self.error.emit(str(ex))
