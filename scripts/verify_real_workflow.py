"""Complete verification script testing the live GhostSort pipeline on real disk files:
1. Scan folder uji
2. Klasifikasi & duplicate detection
3. Review plan & validation
4. Apply / execution
5. Lihat history
6. Undo / rollback
"""
import shutil
import sys
from pathlib import Path

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ghostsort.storage.database import Database
from ghostsort.storage.repositories import (
    FileRepository,
    RuleRepository,
    PlanRepository,
    SessionRepository,
    SettingsRepository,
)
from ghostsort.application.settings_service import SettingsService
from ghostsort.application.scan_service import ScanService
from ghostsort.application.intelligence_service import IntelligenceService
from ghostsort.application.planning_service import PlanningService
from ghostsort.application.execution_service import ExecutionService
from ghostsort.application.recovery_service import RecoveryService
from scripts.generate_test_files import generate_sample_dataset


def main():
    print("=" * 60)
    print("GHOSTSORT — REAL WORKFLOW VERIFICATION TEST")
    print("=" * 60)

    test_base = Path("local_test_data").resolve()
    if test_base.exists():
        shutil.rmtree(test_base)
    test_base.mkdir(parents=True, exist_ok=True)

    inbox = test_base / "sample_inbox"
    library = test_base / "organized_library"
    db_file = test_base / "test_ghostsort.db"

    # Step 0: Create test folder with real files
    print("\n[Step 0] Creating test files in sample inbox...")
    generate_sample_dataset(inbox)

    # Initialize Services with SQLite DB
    db = Database(str(db_file))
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

    # Step 1: Scan folder uji
    print("\n[Step 1] Scanning test folder...")
    session = scan_svc.run_scan(root_paths=[inbox], recursive=True)
    print(f"-> Scan completed: {session.files_scanned} files discovered.")
    assert session.files_scanned >= 6, f"Expected at least 6 files, got {session.files_scanned}"

    # Step 2: Klasifikasi
    print("\n[Step 2] Running classification & duplicate detection...")
    intel_svc.analyze_inventory()
    dup_groups = intel_svc.find_duplicates()
    records = file_repo.list_all()
    print("-> Classified files:")
    for r in records:
        print(f"   * {r.name}: category='{r.category}', confidence={r.confidence:.2f}, duplicate_group={r.duplicate_group_id}")

    # Check that duplicates were detected
    dup_records = [r for r in records if r.duplicate_group_id is not None]
    print(f"-> Detected {len(dup_records)} duplicate files in exact match group.")
    assert len(dup_records) == 2, "Exact duplicate pair not properly identified!"

    # Step 3: Review plan & validation
    print("\n[Step 3] Generating & reviewing organization plan...")
    plan = plan_svc.create_plan(destination_root=library)
    print(f"-> Plan ID: {plan.id}")
    print(f"-> Proposed actions count: {len(plan.items)}")
    print(f"-> Plan validated state: {plan.validated}")
    for item in plan.items[:5]:
        print(f"   * Action: '{Path(item.source_path).name}' -> '{Path(item.destination_path).relative_to(library)}' ({item.status.value})")

    assert plan.validated is True, "Plan validation failed!"
    assert len(plan.items) > 0, "No operations were planned!"

    # Step 4: Apply plan
    print("\n[Step 4] Applying approved operations safely...")
    applied_count = exec_svc.execute_plan(plan)
    print(f"-> Applied {applied_count} file moves successfully.")
    assert applied_count > 0, "Zero files were moved!"

    # Check that destination files exist
    calc_dest = library / "Documents" / "Academic" / "calculus_hw4_solutions.pdf"
    print(f"-> Checking moved academic document: {calc_dest.exists()} ({calc_dest})")
    assert calc_dest.exists(), f"Destination file not found: {calc_dest}"

    # Step 5: Lihat history
    print("\n[Step 5] Checking operation history / journal...")
    recent_ops = recovery_svc.list_recent_operations()
    print(f"-> Found {len(recent_ops)} recorded operations in history:")
    for op in recent_ops[:5]:
        print(f"   * [{op.status.value}] {Path(op.source_path).name} -> {op.destination_path}")

    assert len(recent_ops) > 0, "No operations found in history!"

    # Step 6: Undo / rollback
    print("\n[Step 6] Testing undo / rollback of operation...")
    target_op = next(op for op in recent_ops if "calculus_hw4_solutions.pdf" in op.source_path)
    print(f"-> Rolling back operation for '{Path(target_op.source_path).name}'...")
    rollback_ok = recovery_svc.rollback(target_op)
    print(f"-> Rollback successful: {rollback_ok}")
    assert rollback_ok is True, "Rollback failed!"

    # Verify disk state after rollback
    restored_orig = inbox / "calculus_hw4_solutions.pdf"
    assert restored_orig.exists(), f"Source file was not restored to: {restored_orig}"
    assert not calc_dest.exists(), f"Destination file was not cleaned up: {calc_dest}"
    print(f"-> VERIFIED: '{restored_orig.name}' restored to original inbox, destination safely removed.")

    print("\n" + "=" * 60)
    print("ALL REAL WORKFLOW TESTS PASSED PERFECTLY!")
    print("=" * 60)


if __name__ == "__main__":
    main()
