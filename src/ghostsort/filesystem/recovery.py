"""Safe recovery and rollback of completed filesystem operations."""
from __future__ import annotations

import os
import time
import uuid
from pathlib import Path
from typing import Optional, Tuple

from ghostsort.domain.enums import OperationStatus
from ghostsort.domain.errors import RecoveryError
from ghostsort.domain.models import OperationEvent, OperationItem
from ghostsort.filesystem.operations import FileOperationExecutor
from ghostsort.storage.repositories import PlanRepository


class RecoveryManager:
    """Manages safe rollback and reconciliation for operations."""

    def __init__(self, plan_repo: PlanRepository):
        self.plan_repo = plan_repo

    def can_recover(self, item: OperationItem) -> Tuple[bool, str]:
        """
        Check if an operation item is eligible for safe recovery:
        1. Destination must exist.
        2. Destination must not have been modified since operation.
        3. Original source path must be free (no collision).
        """
        if item.status != OperationStatus.COMPLETED:
            return False, f"Operation status is {item.status.value}; only completed operations can be restored."

        dst = Path(item.destination_path).resolve()
        src = Path(item.source_path).resolve()

        if not dst.exists():
            return False, f"File no longer exists at destination: {dst}"

        # Verify destination size hasn't changed
        if dst.stat().st_size != item.file_size:
            return False, f"Destination file size has changed since the move (expected {item.file_size} bytes)."

        # Check if original source location is already taken
        if src.exists():
            return False, f"Original location is already occupied by another file: {src}"

        return True, "Ready for recovery."

    def rollback_item(self, item: OperationItem) -> bool:
        """Roll back a single completed operation item."""
        can_rec, reason = self.can_recover(item)
        if not can_rec:
            self._record_event(item, "recovery_blocked", reason)
            item.status = OperationStatus.RECOVERY_BLOCKED
            item.error_message = reason
            self.plan_repo.update_item_status(item.id, OperationStatus.RECOVERY_BLOCKED, reason)
            return False

        dst = Path(item.destination_path).resolve()
        src = Path(item.source_path).resolve()

        try:
            # Ensure parent of original source exists
            src.parent.mkdir(parents=True, exist_ok=True)

            # Invert: move from destination back to source
            executor = FileOperationExecutor()
            temp_item = OperationItem(
                id=str(uuid.uuid4()),
                plan_id=item.plan_id,
                file_id=item.file_id,
                source_path=str(dst),
                destination_path=str(src),
                operation_type=item.operation_type,
                file_size=item.file_size,
                source_mtime=dst.stat().st_mtime
            )

            success = executor.execute_item(temp_item)
            if success:
                item.status = OperationStatus.RECOVERED
                item.error_message = None
                self.plan_repo.update_item_status(item.id, OperationStatus.RECOVERED)
                self._record_event(item, "recovered", f"Restored file to {src}")
                return True
            else:
                item.status = OperationStatus.RECOVERY_BLOCKED
                item.error_message = temp_item.error_message
                self.plan_repo.update_item_status(item.id, OperationStatus.RECOVERY_BLOCKED, temp_item.error_message)
                return False

        except Exception as ex:
            msg = f"Recovery failed: {str(ex)}"
            self._record_event(item, "recovery_failed", msg)
            self.plan_repo.update_item_status(item.id, OperationStatus.RECOVERY_BLOCKED, msg)
            return False

    def _record_event(self, item: OperationItem, event_type: str, details: str):
        event = OperationEvent(
            id=str(uuid.uuid4()),
            operation_id=item.id,
            event_type=event_type,
            timestamp=time.time(),
            details=details
        )
        self.plan_repo.record_event(event)
