"""Exhaustive edge case tests for GhostSort."""
from pathlib import Path
from ghostsort.domain.enums import ConflictPolicy
from ghostsort.domain.models import FileRecord, OrganizationRule
from ghostsort.intelligence.classifier import FileClassifier
from ghostsort.intelligence.duplicate_detector import DuplicateDetector
from ghostsort.intelligence.extractors.images import ImageExtractor
from ghostsort.intelligence.extractors.pdf import PdfExtractor
from ghostsort.intelligence.extractors.text import TextExtractor
from ghostsort.intelligence.semantic_search import SearchEngine
from ghostsort.safety.conflict_detector import ConflictDetector
from ghostsort.safety.validator import PathValidator
from ghostsort.storage.database import Database
from ghostsort.storage.repositories import FileRepository


def test_empty_zero_byte_files(tmp_path):
    empty_file = tmp_path / "zero_byte.txt"
    empty_file.write_bytes(b"")

    extractor = TextExtractor()
    text, meta = extractor.extract(empty_file)
    assert text == ""

    # Duplicate detector must ignore zero-byte files so they don't count as false redundant space
    rec1 = FileRecord(id="e1", path=str(empty_file), name="zero1.txt", extension=".txt", size_bytes=0, created_at=0, modified_at=0)
    rec2 = FileRecord(id="e2", path=str(empty_file), name="zero2.txt", extension=".txt", size_bytes=0, created_at=0, modified_at=0)

    detector = DuplicateDetector()
    groups = detector.detect_duplicates([rec1, rec2])
    assert len(groups) == 0


def test_unicode_filenames_and_content(tmp_path):
    unicode_file = tmp_path / "日本語の論文_résumé.md"
    unicode_content = "# 日本語のタイトル\n\nフランス語の履歴書 résumé content."
    unicode_file.write_text(unicode_content, encoding="utf-8")

    extractor = TextExtractor()
    text, meta = extractor.extract(unicode_file)
    assert text is not None
    assert "日本語のタイトル" in text
    assert "résumé" in text


def test_corrupted_malformed_pdf_handling(tmp_path):
    corrupt_pdf = tmp_path / "corrupted.pdf"
    corrupt_pdf.write_bytes(b"%PDF-1.4\x00\xff\xee\xddMALFORMED_UNTERMINATED_STREAM")

    extractor = PdfExtractor()
    text, meta = extractor.extract(corrupt_pdf)
    # Extractor must return gracefully without raising unhandled crash
    assert "error" in meta or text is None or isinstance(text, str)


def test_corrupted_image_handling(tmp_path):
    corrupt_img = tmp_path / "broken.jpg"
    corrupt_img.write_bytes(b"\xff\xd8\xff\xe0BROKEN_IMAGE_BYTES_WITHOUT_EOI")

    extractor = ImageExtractor()
    summary, meta = extractor.extract(corrupt_img)
    # Must catch Exception safely
    assert summary is None
    assert "error" in meta


def test_search_special_characters_and_symbols():
    db = Database(":memory:")
    repo = FileRepository(db.get_connection())

    f1 = FileRecord(
        id="s1", path="C:/src/app.py", name="app.py", extension=".py",
        size_bytes=100, created_at=0, modified_at=0, category="Development / Source Code",
        extracted_text="def test_special_chars(): regex = r'^[a-z]+$' # (parenthesis) & * symbols"
    )
    repo.upsert(f1)

    engine = SearchEngine(repo)

    # Queries containing regex symbols, parentheses, quotes should not crash FTS/parser
    res1 = engine.search("test_special_chars()")
    assert len(res1) > 0

    res2 = engine.search("regex = r'^['")
    assert isinstance(res2, list)

    res3 = engine.search("")
    assert len(res3) > 0


def test_conflict_detection_multiple_collisions(tmp_path):
    target = tmp_path / "report.pdf"
    target.touch()

    reserved = {str(target.resolve()).lower()}
    # First collision should suggest "report (1).pdf"
    unique1 = ConflictDetector.find_unique_destination(target, reserved)
    assert unique1.name == "report (1).pdf"

    # If (1) is also taken, suggest (2)
    reserved.add(str(unique1).lower())
    unique2 = ConflictDetector.find_unique_destination(target, reserved)
    assert unique2.name == "report (2).pdf"
