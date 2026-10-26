"""Organization planning and pre-execution validation service."""
from __future__ import annotations

import time
import uuid
from pathlib import Path
from typing import List, Optional

from ghostsort.domain.enums import (
    ConfidenceBand,
    ConflictPolicy,
    FileCategory,
    OperationStatus,
    OperationType,
)
from ghostsort.domain.models import (
    FileRecord,
    OperationItem,
    OperationPlan,
    OrganizationRule,
)
from ghostsort.safety.conflict_detector import ConflictDetector
from ghostsort.safety.validator import PathValidator
from ghostsort.storage.repositories import FileRepository, PlanRepository, RuleRepository


class PlanningService:
    """Generates and validates proposed organization plans before filesystem changes."""

    def __init__(
        self,
        file_repo: FileRepository,
        plan_repo: PlanRepository,
        rule_repo: RuleRepository
    ):
        self.file_repo = file_repo
        self.plan_repo = plan_repo
        self.rule_repo = rule_repo

    def create_plan(
        self,
        destination_root: str | Path,
        root_paths: Optional[List[str]] = None,
        only_high_confidence: bool = False
    ) -> OperationPlan:
        """
        Generate a proposed OperationPlan from the current file inventory.
        Does NOT modify the filesystem.
        """
        dest_root_resolved = Path(destination_root).resolve()
        files = self.file_repo.list_all(limit=100000)

        plan_id = str(uuid.uuid4())
        items: List[OperationItem] = []

        for f in files:
            # Skip unsorted or low confidence files if requested
            if f.category == FileCategory.UNSORTED.value or f.confidence_band == ConfidenceBand.LOW.value:
                continue

            if only_high_confidence and f.confidence_band != ConfidenceBand.HIGH.value:
                continue

            src_path = Path(f.path).resolve()
            # Destination path: dest_root / category_subfolder / filename
            category_parts = [part.strip() for part in f.category.split("/")]
            target_dir = dest_root_resolved
            for part in category_parts:
                target_dir = target_dir / part

            target_path = target_dir / f.name

            # Skip if file is already in its intended destination
            if target_path == src_path:
                continue

            item = OperationItem(
                id=str(uuid.uuid4()),
                plan_id=plan_id,
                file_id=f.id,
                source_path=str(src_path),
                destination_path=str(target_path),
                operation_type=OperationType.MOVE,
                file_size=f.size_bytes,
                source_mtime=f.modified_at,
                source_sha256=f.sha256_hash,
                status=OperationStatus.PLANNED,
                conflict_policy=ConflictPolicy.SUGGEST_NAME,
                category=f.category,
                confidence=f.confidence,
                rule_name=f.category,
                selected=True
            )
            items.append(item)

        # Detect conflicts and apply conflict resolution policies
        resolved_items, conflicts = ConflictDetector.analyze_plan(items)

        plan = OperationPlan(
            id=plan_id,
            created_at=time.time(),
            root_paths=root_paths or [],
            destination_root=str(dest_root_resolved),
            items=resolved_items,
            validated=False,
            conflict_count=conflicts,
            total_bytes=sum(it.file_size for it in resolved_items if it.selected),
            stale=False,
            risk_level="Medium" if conflicts > 0 else "Low"
        )

        self.validate_plan(plan)
        self.plan_repo.save_plan(plan)
        return plan

    def validate_plan(self, plan: OperationPlan) -> bool:
        """
        Verify safety rules for every proposed item in the plan:
        - Source exists and has unchanged mtime
        - Destination root containment
        - No protected system path violation
        - No cycle creation
        """
        dest_root = Path(plan.destination_root).resolve()
        is_all_valid = True

        for item in plan.items:
            if not item.selected:
                continue

            src = Path(item.source_path)
            dst = Path(item.destination_path)

            try:
                # 1. Source verification
                PathValidator.validate_source_path(src)

                # Check if file modified since plan was created
                if abs(src.stat().st_mtime - item.source_mtime) > 0.001:
                    item.status = OperationStatus.PLANNED
                    item.error_message = "Source file was modified after plan creation. Re-scan required."
                    item.selected = False
                    is_all_valid = False
                    continue

                # 2. Destination validation
                PathValidator.validate_destination_path(dst, dest_root, allow_existing=False)

                # 3. Cycle prevention
                if PathValidator.check_cycle(src, dst):
                    item.status = OperationStatus.PLANNED
                    item.error_message = "Cycle detected: cannot move folder into itself."
                    item.selected = False
                    is_all_valid = False
                    continue

                item.status = OperationStatus.VALIDATED
                item.error_message = None

            except Exception as ex:
                item.status = OperationStatus.PLANNED
                item.error_message = str(ex)
                item.selected = False
                is_all_valid = False

        plan.validated = is_all_valid
        return is_all_valid
