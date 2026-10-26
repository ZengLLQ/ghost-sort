"""Script to generate realistic test files for manual or automated evaluation."""
import os
from pathlib import Path


def generate_sample_dataset(target_dir: str | Path):
    target = Path(target_dir)
    target.mkdir(parents=True, exist_ok=True)

    # 1. Academic PDF
    (target / "calculus_hw4_solutions.pdf").write_bytes(
        b"%PDF-1.4\n%Calculus Assignment and Homework Solutions for Mathematics 101.\n"
    )

    # 2. Finance invoice
    (target / "q3_invoice_aws.txt").write_text(
        "Invoice #INV-2026-991\nTotal: $1,420.00\nBilling terms: Net 30. Payment receipt."
    )

    # 3. Work specification
    (target / "product_roadmap_2026.txt").write_text(
        "GhostSort Product Strategy & Roadmap\nQuarterly objectives, client deliverables, and milestones."
    )

    # 4. Screenshot image
    (target / "screenshot_2026_03.png").write_bytes(
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x10\x00\x00\x00\x10\x08\x02\x00\x00\x00"
    )

    # 5. Exact duplicates pair
    content_dup = b"IDENTICAL BACKUP FILE CONTENT FOR EXACT DUPLICATE VERIFICATION" * 50
    (target / "presentation_deck_final.bin").write_bytes(content_dup)
    sub = target / "subfolder"
    sub.mkdir(exist_ok=True)
    (sub / "presentation_deck_copy.bin").write_bytes(content_dup)

    # 6. Disguised executable (signature mismatch)
    (target / "invoice_urgent.pdf").write_bytes(
        b"MZ\x90\x00\x03\x00\x00\x00Disguised executable payload"
    )

    print(f"Generated sample files in: {target.resolve()}")


if __name__ == "__main__":
    generate_sample_dataset("local_test_data/sample_inbox")
