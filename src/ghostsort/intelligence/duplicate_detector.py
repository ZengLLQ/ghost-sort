"""Exact duplicate detector using two-stage fingerprinting."""
from __future__ import annotations

import uuid
from collections import defaultdict
from pathlib import Path
from typing import Callable, Dict, List, Optional

from ghostsort.domain.models import DuplicateGroup, FileRecord
from ghostsort.filesystem.hashing import compute_sample_hash, compute_sha256_streaming


class DuplicateDetector:
    """Detects exact duplicate files through size grouping, sampling, and streaming SHA-256."""

    def __init__(self, cancel_check: Optional[Callable[[], bool]] = None):
        self.cancel_check = cancel_check or (lambda: False)

    def detect_duplicates(
        self,
        files: List[FileRecord],
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> List[DuplicateGroup]:
        """
        Execute multi-stage duplicate detection:
        Stage 1: Group by file size.
        Stage 2: Compute sample hash for files with identical size.
        Stage 3: Compute full streaming SHA-256 for sample hash matches.
        """
        # Stage 1: Group files by size (ignore zero-byte files from duplicate storage calculations)
        size_groups: Dict[int, List[FileRecord]] = defaultdict(list)
        for f in files:
            if f.size_bytes > 0:
                size_groups[f.size_bytes].append(f)

        candidate_size_groups = [group for group in size_groups.values() if len(group) > 1]

        # Stage 2: Sample hashing for size candidates
        sample_groups: Dict[str, List[FileRecord]] = defaultdict(list)
        for group in candidate_size_groups:
            if self.cancel_check():
                return []
            for f in group:
                if not f.sample_hash:
                    f.sample_hash = compute_sample_hash(f.path)
                if f.sample_hash:
                    sample_groups[f"{f.size_bytes}_{f.sample_hash}"].append(f)

        candidate_sample_groups = [group for group in sample_groups.values() if len(group) > 1]

        # Stage 3: Full streaming SHA-256 for verified sample candidates
        hash_groups: Dict[str, List[FileRecord]] = defaultdict(list)
        total_candidates = sum(len(g) for g in candidate_sample_groups)
        processed = 0

        for group in candidate_sample_groups:
            if self.cancel_check():
                return []

            for f in group:
                if self.cancel_check():
                    return []

                if not f.sha256_hash:
                    h, is_stable = compute_sha256_streaming(f.path)
                    if is_stable and h:
                        f.sha256_hash = h

                if f.sha256_hash:
                    hash_groups[f.sha256_hash].append(f)

                processed += 1
                if progress_callback:
                    progress_callback(processed, total_candidates)

        # Build final DuplicateGroup domain entities
        results: List[DuplicateGroup] = []
        for sha256_val, group_files in hash_groups.items():
            if len(group_files) > 1:
                group_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, sha256_val))

                # Mark records as duplicate
                for f in group_files:
                    f.is_duplicate = True
                    f.duplicate_group_id = group_id

                # Pick preferred file: cleanest/shallowest path, then oldest creation
                preferred = min(group_files, key=lambda f: (f.path.count("\\") + f.path.count("/"), f.created_at))

                results.append(DuplicateGroup(
                    id=group_id,
                    sha256_hash=sha256_val,
                    file_size=group_files[0].size_bytes,
                    files=group_files,
                    preferred_file_id=preferred.id,
                    suggestion_reason=f"Preferred: shortest path depth and earliest creation date ({preferred.name})."
                ))

        # Sort by total potential wasted space descending
        results.sort(key=lambda g: g.potential_savings_bytes, reverse=True)
        return results
