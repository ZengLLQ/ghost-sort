# Changelog

All notable changes to GhostSort will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-10-26

### Added
- **Design System Translation**: Implemented Origin-inspired dark aesthetic using Obsidian (`#0f1011`), Abyss (`#090a0b`), Graphite (`#2e2e2e`), and Steel (`#3f4041`) with 21:1 AAA high-contrast primary CTA buttons.
- **Three-Voice Typography**: Added font subsystem supporting serif display, clean interface sans-serif, and bundled Roboto Mono for technical labels, hashes, and measurements.
- **Recursive File Scanner**: Implemented safe, non-mutating folder scanner with symlink and junction cycle guards.
- **Magic Byte Verification**: Added signature verification supporting PDF, PNG, JPG, GIF, ZIP, and PE executables to detect disguised file extensions.
- **Document & Content Extractors**: Built safe content extraction for PDF (`pypdf`), DOCX (`python-docx`), XLSX (`openpyxl`), EXIF metadata (`Pillow`), Audio tags (`mutagen`), and plain text.
- **Rules Engine & Explainable Classifier**: Multi-signal evidence accumulation with calibrated confidence bands (`High`, `Medium`, `Low`).
- **Exact Duplicate Clustering**: Memory-efficient streaming SHA-256 detection with potential storage savings calculations.
- **Plan & Pre-Execution Safety**: Explicit approval barrier with automated collision resolution (`suggest_name`), cycle protection, and system path shielding.
- **Operation Journaling & Recovery**: State-machine tracked moves with verified atomic same-volume operations, cross-volume stream copy-sync-unlink, and safe single-click rollback.
- **Local Search Engine**: SQLite FTS5-backed search with tokenized semantic context scoring.
- **Comprehensive Test Suite**: 32 unit, security, recovery, edge-case, and UI smoke tests.
- **Windows Packaging Configuration**: Standalone build automation and PyInstaller spec.
