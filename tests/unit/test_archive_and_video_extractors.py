"""Tests for archive (ZIP/CBZ) and video extractors."""
from __future__ import annotations

import io
import zipfile
from pathlib import Path
import pytest

from ghostsort.intelligence.extractors.archive import ZipExtractor
from ghostsort.intelligence.extractors.video import VideoExtractor


def test_zip_extractor_metadata(tmp_path: Path):
    zip_path = tmp_path / "test_archive.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("document.txt", "Hello world from inside zip archive")
        zf.writestr("subfolder/image.png", b"\x89PNG\r\n\x1a\nfakeimagebytes")

    extractor = ZipExtractor()
    assert extractor.can_extract(zip_path, ".zip")

    text, metadata = extractor.extract(zip_path)
    assert metadata["file_count"] == 2
    assert "document.txt" in metadata["sample_files"]
    assert "subfolder/image.png" in metadata["sample_files"]
    assert metadata["uncompressed_bytes"] > 0
    assert "ZIP Archive containing 2 files" in text


def test_zip_extractor_corrupted_file(tmp_path: Path):
    bad_zip = tmp_path / "broken.zip"
    bad_zip.write_bytes(b"NOT A REAL ZIP FILE DATA")

    extractor = ZipExtractor()
    assert extractor.can_extract(bad_zip, ".zip")
    text, metadata = extractor.extract(bad_zip)
    assert text is None
    assert "error" in metadata


def test_video_extractor_can_extract(tmp_path: Path):
    mp4_file = tmp_path / "test_video.mp4"
    mp4_file.write_bytes(b"\x00\x00\x00\x20ftypisom\x00\x00\x02\x00isomiso2mp41")

    extractor = VideoExtractor()
    assert extractor.can_extract(mp4_file, ".mp4")
    text, metadata = extractor.extract(mp4_file)
    # Even if minimal header has no streams, shouldn't crash
    assert isinstance(metadata, dict)
