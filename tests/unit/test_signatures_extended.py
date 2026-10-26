"""Extended signature verification tests including extensionless files and aliases."""
from pathlib import Path
from ghostsort.filesystem.signatures import detect_signature, verify_signature_match


def test_extensionless_file_not_flagged_as_mismatch(tmp_path: Path):
    """Extensionless files with valid magic signatures should not be flagged as deceptive mismatches."""
    pdf_bytes = b"%PDF-1.7\r\n1 0 obj\r\n<<>>\r\nendobj\r\ntrailer\r\n<<>>\r\n%%EOF"
    no_ext_file = tmp_path / "document_without_extension"
    no_ext_file.write_bytes(pdf_bytes)

    verified, mismatch, detected_mime = verify_signature_match(no_ext_file)
    assert detected_mime == "application/pdf"
    assert verified is True
    assert mismatch is False  # Must NOT be flagged as deceptive mismatch!


def test_jpeg_jpg_alias_not_flagged_as_mismatch(tmp_path: Path):
    """JPEG files ending in .jpg should match image/jpeg signature."""
    jpeg_bytes = b"\xFF\xD8\xFF\xE0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    jpg_file = tmp_path / "photo.jpg"
    jpg_file.write_bytes(jpeg_bytes)

    verified, mismatch, detected_mime = verify_signature_match(jpg_file)
    assert detected_mime == "image/jpeg"
    assert verified is True
    assert mismatch is False
