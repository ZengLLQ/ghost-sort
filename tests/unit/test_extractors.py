"""Unit tests for format content extractors."""
from ghostsort.intelligence.extractors.text import TextExtractor
from ghostsort.intelligence.extractors.images import ImageExtractor


def test_text_extractor(tmp_path):
    txt_file = tmp_path / "notes.md"
    txt_file.write_text("# GhostSort Architecture\n\nExplainable local-first file classification.", encoding="utf-8")

    extractor = TextExtractor()
    assert extractor.can_extract(txt_file, ".md")

    text, meta = extractor.extract(txt_file)
    assert text is not None
    assert "Explainable local-first" in text
    assert meta["line_count"] == 3


def test_image_extractor(tmp_path):
    from PIL import Image

    img_path = tmp_path / "test.png"
    img = Image.new("RGB", (200, 100), color=(15, 16, 17))
    img.save(img_path)

    extractor = ImageExtractor()
    assert extractor.can_extract(img_path, ".png")

    summary, meta = extractor.extract(img_path)
    assert meta["width"] == 200
    assert meta["height"] == 100
    assert meta["format"] == "PNG"
