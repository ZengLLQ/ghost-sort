"""Tests for atomic move safety, source size verification, and journal reconciliation."""
import os
import time
from pathlib import Path
import pytest

from ghostsort.application.recovery_service import RecoveryService
from ghostsort.domain.enums import OperationStatus, OperationType
from ghostsort.domain.models import FileRecord, OperationItem, OperationPlan
from ghostsort.filesystem.operations import FileOperationExecutor
from ghostsort.storage.database import Database
from ghostsort.storage.repositories import FileRepository, PlanRepository


def test_atomic_move_refuses_to_overwrite_existing_destination(tmp_path: Path):
    src = tmp_path / "original.txt"
    src.write_text("important source content")
    dst = tmp_path / "destination.txt"
    dst.write_text("pre-existing target content that must not be overwritten")

    db_path = tmp_path / "test_exec.db"
    db = Database(db_path)
    plan_repo = PlanRepository(db)

    item = OperationItem(
        id="item-exec-1",
        plan_id="plan-1",
        file_id="f1",
        source_path=str(src),
        destination_path=str(dst),
        operation_type=OperationType.MOVE,
        file_size=src.stat().st_size,
        source_mtime=src.stat().st_mtime,
        status=OperationStatus.PLANNED
    )

    executor = FileOperationExecutor(plan_repo=plan_repo)
    success = executor.execute_item(item)
    assert success is False
    assert item.status == OperationStatus.FAILED
    assert "already exists" in item.error_message or "collision" in item.error_message
    # Both files must remain intact!
    assert src.read_text() == "important source content"
    assert dst.read_text() == "pre-existing target content that must not be overwritten"


def test_execution_detects_source_size_change(tmp_path: Path):
    src = tmp_path / "data.csv"
    src.write_text("initial small data")
    dst = tmp_path / "organized" / "data.csv"

    db = Database(tmp_path / "test_size.db")
    plan_repo = PlanRepository(db)

    item = OperationItem(
        id="item-size-1",
        plan_id="plan-1",
        file_id="f2",
        source_path=str(src),
        destination_path=str(dst),
        operation_type=OperationType.MOVE,
        file_size=10,  # Planned with 10 bytes, but actual is 18 bytes
        source_mtime=src.stat().st_mtime,
        status=OperationStatus.PLANNED
    )

    executor = FileOperationExecutor(plan_repo=plan_repo)
    success = executor.execute_item(item)
    assert success is False
    assert item.status == OperationStatus.FAILED
    assert "size changed" in item.error_message.lower()


def test_recovery_service_reconciles_interrupted_operation(tmp_path: Path):
    src = tmp_path / "photo.jpg"
    src.write_text("photo data")
    dst_dir = tmp_path / "Photos"
    dst_dir.mkdir()
    dst = dst_dir / "photo.jpg"

    # Also simulate an orphan temp file left behind by an interrupted process
    stale_tmp = dst_dir / ".ghostsort_tmp_1234abcd_photo.jpg"
    stale_tmp.write_text("half-written temp data")

    db = Database(tmp_path / "test_recon.db")
    plan_repo = PlanRepository(db)
    file_repo = FileRepository(db)

    file_rec = FileRecord(
        id="f-photo-1",
        path=str(src),
        name="photo.jpg",
        extension=".jpg",
        size_bytes=src.stat().st_size,
        created_at=time.time(),
        modified_at=src.stat().st_mtime,
        category="Images"
    )
    file_repo.upsert(file_rec)

    item = OperationItem(
        id="item-recon-1",
        plan_id="plan-1",
        file_id="f-photo-1",
        source_path=str(src),
        destination_path=str(dst),
        operation_type=OperationType.MOVE,
        file_size=src.stat().st_size,
        source_mtime=src.stat().st_mtime,
        status=OperationStatus.IN_PROGRESS
    )
    plan_repo.ensure_item_saved(item)

    recovery_service = RecoveryService(plan_repo, file_repo)
    reconciled = recovery_service.reconcile_interrupted()

    assert len(reconciled) == 1
    assert reconciled[0].status == OperationStatus.INTERRUPTED
    # Stale temporary file must have been automatically cleaned up!
    assert not stale_tmp.exists()


def test_rollback_restores_file_and_inventory(tmp_path: Path):
    src = tmp_path / "notes.txt"
    dst = tmp_path / "Archive" / "renamed_notes.txt"
    dst.parent.mkdir()
    # Write destination file as if moved
    dst.write_text("my notes content")

    db = Database(tmp_path / "test_rollback.db")
    plan_repo = PlanRepository(db)
    file_repo = FileRepository(db)

    file_rec = FileRecord(
        id="f-note-1",
        path=str(dst),
        name="renamed_notes.txt",
        extension=".txt",
        size_bytes=dst.stat().st_size,
        created_at=time.time(),
        modified_at=dst.stat().st_mtime,
        category="Documents"
    )
    file_repo.upsert(file_rec)

    item = OperationItem(
        id="item-rb-1",
        plan_id="plan-1",
        file_id="f-note-1",
        source_path=str(src),
        destination_path=str(dst),
        operation_type=OperationType.MOVE,
        file_size=dst.stat().st_size,
        source_mtime=time.time(),
        status=OperationStatus.COMPLETED
    )
    plan_repo.ensure_item_saved(item)

    recovery_service = RecoveryService(plan_repo, file_repo)
    can_rec, reason = recovery_service.check_eligibility(item)
    assert can_rec is True

    rolled_back = recovery_service.rollback(item)
    assert rolled_back is True
    assert src.exists()
    assert not dst.exists()

    # Verify inventory was updated
    updated_rec = file_repo.get_by_id("f-note-1")
    assert updated_rec.path == str(src)
    assert updated_rec.name == "notes.txt"
