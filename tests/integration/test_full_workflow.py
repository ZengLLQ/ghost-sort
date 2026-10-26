"""End-to-end integration test exercising the full GhostSort pipeline."""
from pathlib import Path
from ghostsort.application.execution_service import ExecutionService
from ghostsort.application.intelligence_service import IntelligenceService
from ghostsort.application.planning_service import PlanningService
from ghostsort.application.recovery_service import RecoveryService
from ghostsort.application.scan_service import ScanService
from ghostsort.application.settings_service import SettingsService
from ghostsort.domain.enums import OperationStatus
from ghostsort.domain.models import OrganizationRule
from ghostsort.storage.database import Database
from ghostsort.storage.repositories import (
    FileRepository,
    PlanRepository,
    RuleRepository,
    SessionRepository,
    SettingsRepository,
)


def test_full_pipeline_workflow(tmp_path):
    # Setup test filesystem
    source_dir = tmp_path / "messy_inbox"
    source_dir.mkdir()

    dest_dir = tmp_path / "organized_library"
    dest_dir.mkdir()

    # Create dummy files
    f_academic = source_dir / "calculus_homework.pdf"
    f_academic.write_bytes(b"%PDF-1.4\n%Calculus Assignment and Syllabus\n")

    f_invoice = source_dir / "march_invoice.txt"
    f_invoice.write_text("Total Amount Due: $450.00 - Billing and tax receipt.")

    f_photo = source_dir / "holiday.jpg"
    f_photo.write_bytes(b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")

    # In-memory database
    db = Database(":memory:")
    conn = db.get_connection()

    file_repo = FileRepository(conn)
    rule_repo = RuleRepository(conn)
    plan_repo = PlanRepository(conn)
    session_repo = SessionRepository(conn)
    settings_repo = SettingsRepository(conn)

    settings_svc = SettingsService(settings_repo, rule_repo)
    scan_svc = ScanService(file_repo, session_repo)
    intel_svc = IntelligenceService(file_repo, rule_repo)
    plan_svc = PlanningService(file_repo, plan_repo, rule_repo)
    exec_svc = ExecutionService(plan_repo, file_repo)
    recovery_svc = RecoveryService(plan_repo, file_repo)

    # 1. Scan folder
    session = scan_svc.run_scan(root_paths=[source_dir])
    assert session.files_scanned == 3
    assert file_repo.count_all() == 3

    # 2. Analyze and classify
    intel_svc.analyze_inventory()
    academic_rec = file_repo.get_by_path(str(f_academic.resolve()))
    assert academic_rec is not None
    assert "Academic" in academic_rec.category

    # 3. Generate and validate plan
    plan = plan_svc.create_plan(destination_root=dest_dir)
    assert plan.validated is True
    assert plan.selected_count > 0

    # 4. Execute approved plan
    moved_count = exec_svc.execute_plan(plan)
    assert moved_count > 0

    # 5. Verify filesystem state
    assert not f_academic.exists()
    assert (dest_dir / "Documents" / "Academic" / "calculus_homework.pdf").exists()

    # 6. Test Recovery / Rollback
    ops = recovery_svc.list_recent_operations()
    assert len(ops) > 0
    target_op = [op for op in ops if "calculus_homework.pdf" in op.source_path][0]
    rollback_ok = recovery_svc.rollback(target_op)

    assert rollback_ok is True
    assert f_academic.exists()
    assert not (dest_dir / "Documents" / "Academic" / "calculus_homework.pdf").exists()
