"""Unit tests for file classification and confidence scoring."""
from pathlib import Path
from ghostsort.domain.enums import ConfidenceBand
from ghostsort.domain.models import FileRecord, OrganizationRule
from ghostsort.intelligence.classifier import FileClassifier


def test_classifier_with_evidence(tmp_path):
    pdf = tmp_path / "calculus_homework.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%Calculus Assignment Solutions\n")

    rules = [
        OrganizationRule(
            id="rule_academic",
            name="Academic",
            enabled=True,
            priority=10,
            conditions={"extensions": [".pdf"], "keywords": ["homework", "calculus"]},
            destination_template="Documents/Academic"
        )
    ]

    classifier = FileClassifier(rules=rules, extract_content=False)
    rec = FileRecord(
        id="rec1",
        path=str(pdf),
        name=pdf.name,
        extension=".pdf",
        size_bytes=pdf.stat().st_size,
        created_at=0,
        modified_at=0
    )

    res = classifier.classify_file(rec)
    assert res.category == "Documents/Academic"
    assert res.confidence >= 0.85
    assert res.band == ConfidenceBand.HIGH
    assert rec.signature_verified is True
    assert rec.mismatch_detected is False


def test_classifier_penalizes_signature_mismatch(tmp_path):
    fake_doc = tmp_path / "tax_form.pdf"
    fake_doc.write_bytes(b"MZ\x00\x00\x00fake executable content")

    rules = [
        OrganizationRule(
            id="rule_finance",
            name="Finance",
            enabled=True,
            priority=10,
            conditions={"extensions": [".pdf"], "keywords": ["tax"]},
            destination_template="Documents/Finance"
        )
    ]

    classifier = FileClassifier(rules=rules, extract_content=False)
    rec = FileRecord(
        id="rec2",
        path=str(fake_doc),
        name=fake_doc.name,
        extension=".pdf",
        size_bytes=fake_doc.stat().st_size,
        created_at=0,
        modified_at=0
    )

    res = classifier.classify_file(rec)
    # The signature mismatch penalty drastically drops confidence and triggers review!
    assert rec.mismatch_detected is True
    assert res.requires_review is True
