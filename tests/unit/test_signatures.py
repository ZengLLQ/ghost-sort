"""Unit tests for magic byte file signature verification."""
import tempfile
from pathlib import Path
from ghostsort.filesystem.signatures import detect_signature, verify_signature_match


def test_pdf_signature(tmp_path):
    pdf_file = tmp_path / "sample.pdf"
    pdf_file.write_bytes(b"%PDF-1.4\n%test content\n")

    fmt, mime = detect_signature(pdf_file)
    assert fmt == "pdf"
    assert mime == "application/pdf"

    verified, mismatch, detected_mime = verify_signature_match(pdf_file)
    assert verified is True
    assert mismatch is False
    assert detected_mime == "application/pdf"


def test_png_signature(tmp_path):
    png_file = tmp_path / "image.png"
    png_file.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")

    fmt, mime = detect_signature(png_file)
    assert fmt == "png"
    assert mime == "image/png"

    verified, mismatch, detected_mime = verify_signature_match(png_file)
    assert verified is True
    assert mismatch is False


def test_mismatch_detection_exe_as_pdf(tmp_path):
    fake_pdf = tmp_path / "urgent_receipt.pdf"
    # Windows MZ executable header
    fake_pdf.write_bytes(b"MZ\x90\x00\x03\x00\x00\x00")

    fmt, mime = detect_signature(fake_pdf)
    assert fmt == "exe"

    verified, mismatch, detected_mime = verify_signature_match(fake_pdf)
    assert verified is True
    assert mismatch is True  # Crucial safety check: detected executable disguised as PDF!
