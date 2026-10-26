"""File signature and magic byte verification."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Tuple

SIGNATURE_MAP = {
    "pdf": [(0, b"%PDF-", "application/pdf")],
    "png": [(0, b"\x89PNG\r\n\x1a\n", "image/png")],
    "jpeg": [(0, b"\xff\xd8\xff", "image/jpeg")],
    "gif": [(0, b"GIF87a", "image/gif"), (0, b"GIF89a", "image/gif")],
    "zip": [(0, b"PK\x03\x04", "application/zip")],
    "exe": [(0, b"MZ", "application/x-msdownload")],
    "flac": [(0, b"fLaC", "audio/flac")],
    "ogg": [(0, b"OggS", "audio/ogg")],
    "7z": [(0, b"7z\xbc\xaf\x27\x1c", "application/x-7z-compressed")],
    "rar": [(0, b"Rar!\x1a\x07", "application/x-rar-compressed")],
}


def read_file_header(file_path: Path | str, num_bytes: int = 512) -> bytes:
    """Safely read initial bytes of a file."""
    try:
        with open(file_path, "rb") as f:
            return f.read(num_bytes)
    except Exception:
        return b""


def detect_signature(file_path: Path | str) -> Tuple[Optional[str], Optional[str]]:
    """
    Inspect header bytes of a file and return (format_name, mime_type).
    Returns (None, None) if unknown.
    """
    header = read_file_header(file_path, 512)
    if not header:
        return None, None

    # Check MP4 / MOV: offset 4 contains 'ftyp'
    if len(header) >= 12 and header[4:8] == b"ftyp":
        return "mp4", "video/mp4"

    # Check MP3: ID3 header or MPEG sync
    if header.startswith(b"ID3") or (len(header) >= 2 and header[0] == 0xFF and (header[1] & 0xE0) == 0xE0):
        return "mp3", "audio/mpeg"

    for fmt, sigs in SIGNATURE_MAP.items():
        for offset, magic, mime in sigs:
            if len(header) >= offset + len(magic):
                if header[offset:offset + len(magic)] == magic:
                    return fmt, mime

    return None, None


def verify_signature_match(file_path: Path | str) -> Tuple[bool, bool, str]:
    """
    Verify whether the detected file signature aligns with its file extension.
    Returns: (signature_verified, mismatch_detected, detected_mime)
    """
    p = Path(file_path)
    ext = p.suffix.lower().lstrip(".")
    detected_fmt, detected_mime = detect_signature(file_path)

    if not detected_fmt:
        # Unknown signature, cannot confirm mismatch
        return False, False, detected_mime or "application/octet-stream"

    # Office open XML documents (docx, xlsx, pptx) are packaged as zip files
    zip_extensions = {"zip", "docx", "xlsx", "pptx", "jar", "apk"}
    jpeg_extensions = {"jpg", "jpeg", "jpe"}

    if detected_fmt == "zip" and ext in zip_extensions:
        return True, False, "application/zip" if ext == "zip" else f"application/vnd.openxmlformats-{ext}"

    if detected_fmt == "jpeg" and ext in jpeg_extensions:
        return True, False, "image/jpeg"

    if detected_fmt == ext:
        return True, False, detected_mime or "application/octet-stream"

    # Signature is known, but does not match extension!
    # e.g., an EXE named invoice.pdf or PNG named photo.jpg
    return True, True, detected_mime or "application/octet-stream"
