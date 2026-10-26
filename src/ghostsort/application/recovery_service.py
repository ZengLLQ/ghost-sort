"""Recovery and rollback application service."""
from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from ghostsort.domain.enums import OperationStatus
from ghostsort.domain.models import OperationItem
from ghostsort.filesystem.recovery import RecoveryManager
from ghostsort.storage.repositories import FileRepository, PlanRepository


class RecoveryService:
    """Coordinates rollback of completed operations and recovery of interrupted state."""

    def __init__(self, plan_repo: PlanRepository, file_repo: FileRepository):
        self.plan_repo = plan_repo
        self.file_repo = file_repo
        self.manager = RecoveryManager(plan_repo)

    def check_eligibility(self, item: OperationItem) -> Tuple[bool, str]:
        """Check if an item can be safely restored."""
        return self.manager.can_recover(item)

    def rollback(self, item: OperationItem) -> bool:
        """Roll back an operation item to its original location."""
        success = self.manager.rollback_item(item)
        if success:
            # Restore path and names in file inventory
            rec = self.file_repo.get_by_id(item.file_id)
            if rec:
                src_p = Path(item.source_path)
                rec.path = str(src_p)
                rec.name = src_p.name
                rec.extension = src_p.suffix.lower()
                self.file_repo.upsert(rec)
        return success

    def list_recent_operations(self, limit: int = 100) -> List[OperationItem]:
        return self.plan_repo.list_operations(limit=limit)

    def reconcile_interrupted(self) -> List[OperationItem]:
        """Inspect and handle any operations interrupted by unexpected shutdown."""
        interrupted = self.plan_repo.get_interrupted_operations()
        reconciled = []
        for item in interrupted:
            src = Path(item.source_path)
            dst = Path(item.destination_path)

            # Clean any stale temporary move files (.ghostsort_tmp_*) in dst parent directory
            if dst.parent.exists():
                for tmp_file in dst.parent.glob(".ghostsort_tmp_*"):
                    try:
                        if tmp_file.is_file():
                            tmp_file.unlink()
                    except Exception:
                        pass

            # Inspect disk state: if destination file exists with correct size, move actually finished
            if dst.exists() and dst.stat().st_size == item.file_size:
                item.status = OperationStatus.COMPLETED
                self.plan_repo.update_item_status(item.id, OperationStatus.COMPLETED)
                rec = self.file_repo.get_by_id(item.file_id)
                if rec:
                    rec.path = str(dst)
                    rec.name = dst.name
                    rec.extension = dst.suffix.lower()
                    self.file_repo.upsert(rec)
            elif src.exists():
                item.status = OperationStatus.INTERRUPTED
                item.error_message = "Operation was interrupted before filesystem commit."
                self.plan_repo.update_item_status(item.id, OperationStatus.INTERRUPTED, item.error_message)
            else:
                item.status = OperationStatus.FAILED
                item.error_message = "Operation interrupted: both source and destination missing."
                self.plan_repo.update_item_status(item.id, OperationStatus.FAILED, item.error_message)

            reconciled.append(item)
        return reconciled
