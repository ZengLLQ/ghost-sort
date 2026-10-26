"""Plan execution coordinator."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Callable, Optional

from ghostsort.domain.enums import OperationStatus
from ghostsort.domain.models import OperationPlan
from ghostsort.filesystem.operations import FileOperationExecutor
from ghostsort.storage.repositories import FileRepository, PlanRepository


class ExecutionService:
    """Executes validated and approved operation plans safely."""

    def __init__(self, plan_repo: PlanRepository, file_repo: FileRepository):
        self.plan_repo = plan_repo
        self.file_repo = file_repo
        self.executor = FileOperationExecutor(plan_repo=self.plan_repo)

    def execute_plan(
        self,
        plan: OperationPlan,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None
    ) -> int:
        """
        Execute all selected items in an approved plan.
        Returns count of successfully moved files.
        """
        selected_items = [it for it in plan.items if it.selected]
        total = len(selected_items)
        success_count = 0

        for i, item in enumerate(selected_items):
            if cancel_check and cancel_check():
                item.status = OperationStatus.INTERRUPTED
                self.plan_repo.update_item_status(item.id, OperationStatus.INTERRUPTED, "Operation cancelled by user.")
                break

            # Re-verify and execute
            success = self.executor.execute_item(item)
            if success:
                success_count += 1
                # Update file record path, name, and extension in inventory
                rec = self.file_repo.get_by_id(item.file_id)
                if rec:
                    dst_p = Path(item.destination_path)
                    rec.path = str(dst_p)
                    rec.name = dst_p.name
                    rec.extension = dst_p.suffix.lower()
                    self.file_repo.upsert(rec)

            if progress_callback:
                progress_callback(i + 1, total, item.destination_path)

        return success_count
