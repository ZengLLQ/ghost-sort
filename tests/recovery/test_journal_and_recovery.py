"""Tests for operation journal, rollback, and recovery."""
import sqlite3
import time
from pathlib import Path
from ghostsort.domain.enums import OperationStatus, OperationType
from ghostsort.domain.models import OperationItem
from ghostsort.filesystem.operations import FileOperationExecutor
from ghostsort.filesystem.recovery import RecoveryManager
from ghostsort.storage.database import Database
from ghostsort.storage.repositories import PlanRepository


def test_operation_rollback(tmp_path):
    db = Database(":memory:")
    plan_repo = PlanRepository(db.get_connection())

    src = tmp_path / "original.pdf"
    src.write_bytes(b"%PDF-1.4\nTest document\n")
    dst = tmp_path / "organized" / "original.pdf"

    item = OperationItem(
        id="item1",
        plan_id="plan1",
        file_id="f1",
        source_path=str(src),
        destination_path=str(dst),
        operation_type=OperationType.MOVE,
        file_size=src.stat().st_size,
        source_mtime=src.stat().st_mtime
    )

    executor = FileOperationExecutor(plan_repo)
    assert executor.execute_item(item) is True
    assert dst.exists()
    assert not src.exists()

    # Perform Rollback
    manager = RecoveryManager(plan_repo)
    can_rec, msg = manager.can_recover(item)
    assert can_rec is True

    rollback_ok = manager.rollback_item(item)
    assert rollback_ok is True
    assert item.status == OperationStatus.RECOVERED
    assert src.exists()
    assert not dst.exists()


def test_rollback_blocked_if_source_reoccupied(tmp_path):
    db = Database(":memory:")
    plan_repo = PlanRepository(db.get_connection())

    src = tmp_path / "report.docx"
    src.write_text("Original text")
    dst = tmp_path / "archive" / "report.docx"

    item = OperationItem(
        id="item2",
        plan_id="plan1",
        file_id="f2",
        source_path=str(src),
        destination_path=str(dst),
        operation_type=OperationType.MOVE,
        file_size=src.stat().st_size,
        source_mtime=src.stat().st_mtime
    )

    executor = FileOperationExecutor(plan_repo)
    executor.execute_item(item)

    # Re-occupy original source with a new file
    src.write_text("A new conflicting file created by user")

    manager = RecoveryManager(plan_repo)
    can_rec, msg = manager.can_recover(item)

    assert can_rec is False
    assert "already occupied" in msg

    # Rollback must be refused
    assert manager.rollback_item(item) is False
    assert item.status == OperationStatus.RECOVERY_BLOCKED
