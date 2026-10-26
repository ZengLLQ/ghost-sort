"""Intelligence orchestration service for classification and duplicate discovery."""
from __future__ import annotations

from typing import Callable, List, Optional

from ghostsort.domain.models import DuplicateGroup, FileRecord
from ghostsort.intelligence.classifier import FileClassifier
from ghostsort.intelligence.duplicate_detector import DuplicateDetector
from ghostsort.storage.repositories import FileRepository, RuleRepository


class IntelligenceService:
    """Orchestrates classification, content extraction, and duplicate discovery."""

    def __init__(self, file_repo: FileRepository, rule_repo: RuleRepository):
        self.file_repo = file_repo
        self.rule_repo = rule_repo

    def analyze_inventory(
        self,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None
    ):
        """Run classification and content extraction across all files in inventory."""
        rules = self.rule_repo.list_rules(enabled_only=True)
        classifier = FileClassifier(rules=rules, extract_content=True)

        files = self.file_repo.list_all(limit=100000)
        total = len(files)

        for i, file_rec in enumerate(files):
            if cancel_check and cancel_check():
                break

            classifier.classify_file(file_rec)
            self.file_repo.upsert(file_rec)

            if progress_callback:
                progress_callback(i + 1, total, file_rec.name)

    def find_duplicates(
        self,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        cancel_check: Optional[Callable[[], bool]] = None
    ) -> List[DuplicateGroup]:
        """Detect exact duplicate groups across inventory."""
        self.file_repo.clear_duplicate_markers()
        files = self.file_repo.list_all(limit=100000)
        detector = DuplicateDetector(cancel_check=cancel_check)
        groups = detector.detect_duplicates(files, progress_callback=progress_callback)

        # Update duplicate markers in database
        for group in groups:
            for f in group.files:
                self.file_repo.upsert(f)

        return groups
