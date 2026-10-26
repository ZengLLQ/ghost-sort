"""Recovery and rollback application service."""
from __future__ import annotations

from typing import List, Tuple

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
            # Restore path in file inventory
            rec = self.file_repo.get_by_id(item.file_id)
            if rec:
                rec.path = item.source_path
                self.file_repo.upsert(rec)
        return success

    def list_recent_operations(self, limit: int = 100) -> List[OperationItem]:
        return self.plan_repo.list_operations(limit=limit)

    def reconcile_interrupted(self) -> List[OperationItem]:
        """Inspect and handle any operations interrupted by unexpected shutdown."""
        return self.plan_repo.get_interrupted_operations()
