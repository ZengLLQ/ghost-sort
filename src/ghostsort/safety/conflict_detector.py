"""Collision and conflict detection for proposed operation plans."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Set, Tuple

from ghostsort.domain.models import OperationItem


class ConflictDetector:
    """Detect collisions within plans and against the live filesystem."""

    @classmethod
    def find_unique_destination(cls, target_path: Path | str, reserved_paths: Set[str]) -> Path:
        """Generate a guaranteed non-colliding destination path following Windows conventions."""
        p = Path(target_path).resolve()
        stem = p.stem
        suffix = p.suffix
        parent = p.parent

        counter = 1
        candidate = p
        while True:
            candidate_norm = str(candidate).lower()
            if candidate_norm not in reserved_paths and not candidate.exists():
                return candidate
            candidate = parent / f"{stem} ({counter}){suffix}"
            counter += 1

    @classmethod
    def analyze_plan(
        cls,
        items: List[OperationItem]
    ) -> Tuple[List[OperationItem], int]:
        """
        Inspect all items in a plan.
        Detects collisions across items and against the filesystem.
        Resolves conflicts using each item's configured conflict_policy.
        Returns the updated items and the total conflict count.
        """
        reserved_destinations: Set[str] = set()
        conflict_count = 0
        updated_items: List[OperationItem] = []

        for item in items:
            dest = Path(item.destination_path).resolve()
            dest_key = str(dest).lower()
            source = Path(item.source_path).resolve()

            # Case: identical source and destination
            if str(source).lower() == dest_key:
                # No move needed
                item.selected = False
                item.error_message = "Source and destination are identical."
                updated_items.append(item)
                continue

            has_collision = (dest_key in reserved_destinations) or dest.exists()

            if has_collision:
                conflict_count += 1
                if item.conflict_policy.value == "skip":
                    item.selected = False
                    item.error_message = f"Conflict: destination {dest.name} already exists. Skipped by policy."
                elif item.conflict_policy.value == "request_resolution":
                    item.selected = False
                    item.error_message = f"Conflict: destination {dest.name} requires user review."
                elif item.conflict_policy.value == "suggest_name":
                    # Generate a unique alternative name
                    unique_dest = cls.find_unique_destination(dest, reserved_destinations)
                    item.destination_path = str(unique_dest)
                    dest_key = str(unique_dest).lower()
                    item.error_message = f"Resolved collision: renamed to {unique_dest.name}"

            reserved_destinations.add(dest_key)
            updated_items.append(item)

        return updated_items, conflict_count
