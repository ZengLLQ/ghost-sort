"""Unit tests for domain models, enums, and policies."""
import pytest
from ghostsort.domain.enums import (
    ConfidenceBand,
    ConflictPolicy,
    FileCategory,
    OperationStatus,
    OperationType,
)
from ghostsort.domain.models import (
    ClassificationResult,
    DuplicateGroup,
    EvidenceItem,
    FileRecord,
    OperationItem,
    OperationPlan,
    OrganizationRule,
)
from ghostsort.domain.policies import is_valid_windows_filename


def test_windows_filename_validation():
    # Valid names
    assert is_valid_windows_filename("document.pdf")
    assert is_valid_windows_filename("report_2026.docx")
    assert is_valid_windows_filename("test (1).txt")

    # Invalid characters
    assert not is_valid_windows_filename("file<name>.txt")
    assert not is_valid_windows_filename("file:colon.txt")
    assert not is_valid_windows_filename("file/slash.txt")
    assert not is_valid_windows_filename("file|pipe.txt")
    assert not is_valid_windows_filename("file?question.txt")
    assert not is_valid_windows_filename("file*star.txt")

    # Reserved names
    assert not is_valid_windows_filename("CON.txt")
    assert not is_valid_windows_filename("prn.pdf")
    assert not is_valid_windows_filename("aux.jpg")
    assert not is_valid_windows_filename("NUL")
    assert not is_valid_windows_filename("com1.dat")
    assert not is_valid_windows_filename("lpt9.log")

    # Trailing spaces or dots
    assert not is_valid_windows_filename("badname. ")
    assert not is_valid_windows_filename("badname.")


def test_classification_result_serialization():
    evidence = [
        EvidenceItem(source="signature", signal="application/pdf", weight=0.30, description="PDF magic bytes"),
        EvidenceItem(source="keyword", signal="thesis", weight=0.45, description="Academic keyword"),
    ]
    res = ClassificationResult(
        category=FileCategory.DOCUMENTS_ACADEMIC.value,
        confidence=0.88,
        band=ConfidenceBand.HIGH,
        evidence=evidence,
        requires_review=False
    )
    d = res.to_dict()
    assert d["category"] == FileCategory.DOCUMENTS_ACADEMIC.value
    assert d["confidence"] == 0.88
    assert len(d["evidence"]) == 2

    res_restored = ClassificationResult.from_dict(d)
    assert res_restored.category == res.category
    assert res_restored.confidence == res.confidence
    assert len(res_restored.evidence) == 2
    assert res_restored.evidence[0].source == "signature"


def test_duplicate_group_potential_savings():
    f1 = FileRecord(
        id="1", path="C:/a.pdf", name="a.pdf", extension=".pdf", size_bytes=1000, created_at=10, modified_at=10
    )
    f2 = FileRecord(
        id="2", path="C:/b.pdf", name="b.pdf", extension=".pdf", size_bytes=1000, created_at=20, modified_at=20
    )
    f3 = FileRecord(
        id="3", path="C:/c.pdf", name="c.pdf", extension=".pdf", size_bytes=1000, created_at=30, modified_at=30
    )

    group = DuplicateGroup(
        id="grp1",
        sha256_hash="dummyhash",
        file_size=1000,
        files=[f1, f2, f3]
    )
    # (3 - 1) * 1000 = 2000 bytes
    assert group.potential_savings_bytes == 2000
