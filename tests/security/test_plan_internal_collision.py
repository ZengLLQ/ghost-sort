"""Tests for plan collision detection and resolution."""
import time
from pathlib import Path
from ghostsort.domain.enums import ConflictPolicy, OperationStatus, OperationType
from ghostsort.domain.models import OperationItem, OperationPlan
from ghostsort.safety.conflict_detector import ConflictDetector
from ghostsort.application.planning_service import PlanningService
from ghostsort.storage.repositories import FileRepository, PlanRepository, RuleRepository


def test_conflict_detector_resolves_identical_destinations(tmp_path: Path):
    dest_dir = tmp_path / "dest"
    dest_dir.mkdir()

    src1 = tmp_path / "source1.txt"
    src1.write_text("file 1")
    src2 = tmp_path / "source2.txt"
    src2.write_text("file 2")

    item1 = OperationItem(
        id="item-1",
        plan_id="plan-1",
        file_id="f1",
        source_path=str(src1),
        destination_path=str(dest_dir / "target.txt"),
        operation_type=OperationType.MOVE,
        file_size=src1.stat().st_size,
        source_mtime=src1.stat().st_mtime,
        conflict_policy=ConflictPolicy.SUGGEST_NAME,
        selected=True
    )
    item2 = OperationItem(
        id="item-2",
        plan_id="plan-1",
        file_id="f2",
        source_path=str(src2),
        destination_path=str(dest_dir / "target.txt"),
        operation_type=OperationType.MOVE,
        file_size=src2.stat().st_size,
        source_mtime=src2.stat().st_mtime,
        conflict_policy=ConflictPolicy.SUGGEST_NAME,
        selected=True
    )

    resolved, conflicts = ConflictDetector.analyze_plan([item1, item2])
    assert conflicts == 1
    assert resolved[0].destination_path != resolved[1].destination_path
    assert "target (1).txt" in resolved[1].destination_path


def test_validate_plan_detects_intra_plan_collision(tmp_path: Path):
    dest_dir = tmp_path / "dest"
    dest_dir.mkdir()

    src1 = tmp_path / "source1.txt"
    src1.write_text("file 1")
    src2 = tmp_path / "source2.txt"
    src2.write_text("file 2")

    # Both items have identical destination (case-differing on Windows)
    item1 = OperationItem(
        id="item-1",
        plan_id="plan-1",
        file_id="f1",
        source_path=str(src1),
        destination_path=str(dest_dir / "collision.txt"),
        operation_type=OperationType.MOVE,
        file_size=src1.stat().st_size,
        source_mtime=src1.stat().st_mtime,
        selected=True
    )
    item2 = OperationItem(
        id="item-2",
        plan_id="plan-1",
        file_id="f2",
        source_path=str(src2),
        destination_path=str(dest_dir / "COLLISION.TXT"),
        operation_type=OperationType.MOVE,
        file_size=src2.stat().st_size,
        source_mtime=src2.stat().st_mtime,
        selected=True
    )

    plan = OperationPlan(
        id="plan-1",
        created_at=time.time(),
        root_paths=[str(tmp_path)],
        destination_root=str(dest_dir),
        items=[item1, item2],
        validated=False,
        conflict_count=0,
        total_bytes=100
    )

    import sqlite3
    conn = sqlite3.connect(":memory:")
    from ghostsort.storage.migrations import run_migrations
    run_migrations(conn)

    service = PlanningService(FileRepository(conn), PlanRepository(conn), RuleRepository(conn))
    is_valid = service.validate_plan(plan)
    assert is_valid is False
    # Second item should be unselected with collision error
    assert item2.selected is False
    assert "collision" in item2.error_message.lower()
