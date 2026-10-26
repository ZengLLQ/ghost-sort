"""Unit tests for exact duplicate file clustering."""
from pathlib import Path
from ghostsort.domain.models import FileRecord
from ghostsort.intelligence.duplicate_detector import DuplicateDetector


def test_duplicate_detector(tmp_path):
    content1 = b"Identical file content for testing duplicate clusters" * 100
    content2 = b"Different unique content"

    f1 = tmp_path / "copy1.txt"
    f2 = tmp_path / "sub" / "copy2.txt"
    f3 = tmp_path / "unique.txt"

    f1.parent.mkdir(exist_ok=True)
    f2.parent.mkdir(exist_ok=True)

    f1.write_bytes(content1)
    f2.write_bytes(content1)
    f3.write_bytes(content2)

    records = [
        FileRecord(id="1", path=str(f1), name=f1.name, extension=".txt", size_bytes=len(content1), created_at=10, modified_at=10),
        FileRecord(id="2", path=str(f2), name=f2.name, extension=".txt", size_bytes=len(content1), created_at=20, modified_at=20),
        FileRecord(id="3", path=str(f3), name=f3.name, extension=".txt", size_bytes=len(content2), created_at=15, modified_at=15),
    ]

    detector = DuplicateDetector()
    groups = detector.detect_duplicates(records)

    assert len(groups) == 1
    group = groups[0]
    assert len(group.files) == 2
    assert group.potential_savings_bytes == len(content1)
    # The shallower path (f1) is chosen as preferred copy
    assert group.preferred_file_id == "1"
