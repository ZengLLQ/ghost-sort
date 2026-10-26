"""Security tests for safe filesystem operations execution."""
import os
import time
from pathlib import Path
from ghostsort.domain.enums import ConflictPolicy, OperationStatus, OperationType
from ghostsort.domain.models import OperationItem
from ghostsort.filesystem.operations import FileOperationExecutor


def test_safe_move_execution(tmp_path):
    src = tmp_path / "source.txt"
    src.write_text("Confidential Content")
    dst = tmp_path / "organized" / "target.txt"

    item = OperationItem(
        id="op1",
        plan_id="plan1",
        file_id="file1",
        source_path=str(src),
        destination_path=str(dst),
        operation_type=OperationType.MOVE,
        file_size=src.stat().st_size,
        source_mtime=src.stat().st_mtime
    )

    executor = FileOperationExecutor()
    success = executor.execute_item(item)

    assert success is True
    assert item.status == OperationStatus.COMPLETED
    assert not src.exists()
    assert dst.exists()
    assert dst.read_text() == "Confidential Content"


def test_stale_source_modification_blocked(tmp_path):
    src = tmp_path / "draft.txt"
    src.write_text("Initial Draft")
    initial_mtime = src.stat().st_mtime
    dst = tmp_path / "archive" / "draft.txt"

    item = OperationItem(
        id="op2",
        plan_id="plan1",
        file_id="file2",
        source_path=str(src),
        destination_path=str(dst),
        operation_type=OperationType.MOVE,
        file_size=src.stat().st_size,
        source_mtime=initial_mtime
    )

    # Simulate external file modification after plan was created
    time.sleep(0.05)
    src.write_text("Modified draft with new edits!")
    # mtime has changed

    executor = FileOperationExecutor()
    success = executor.execute_item(item)

    # Stale move must be blocked!
    assert success is False
    assert item.status == OperationStatus.FAILED
    assert "modified after planning" in item.error_message
    assert src.exists()
    assert not dst.exists()
