# GhostSort Testing Strategy & Verification Record

## 1. Automated Test Architecture

GhostSort contains an extensive automated test suite covering unit, security, recovery, integration, and UI layers:

- `tests/unit/test_domain.py`: Domain models, serialization, Windows filename validation.
- `tests/unit/test_signatures.py`: Magic byte recognition (PDF, PNG, JPG, ZIP, EXE) and signature mismatch flagging.
- `tests/unit/test_hashing.py`: Streaming SHA-256 chunking and 64KB sample hashing.
- `tests/unit/test_extractors.py`: Content and metadata extractors for text, markdown, and images.
- `tests/unit/test_rules_engine.py`: Prioritized rule matching and keyword discovery.
- `tests/unit/test_classifier.py`: Calibrated confidence bands and mismatch penalties.
- `tests/unit/test_duplicate_detector.py`: Exact duplicate clustering and storage savings calculation.
- `tests/unit/test_edge_cases.py`: Zero-byte files, Unicode filenames, corrupted PDF/images, query syntax resilience, and consecutive collision naming.
- `tests/security/test_protected_paths.py`: System directory restriction enforcement.
- `tests/security/test_path_validator.py`: Path traversal escape and directory cycle detection.
- `tests/security/test_safe_operations.py`: Verified moves and TOCTOU stale plan rejection.
- `tests/recovery/test_journal_and_recovery.py`: Operation rollback and re-occupation conflict prevention.
- `tests/integration/test_full_workflow.py`: Complete end-to-end scanning, classifying, planning, executing, and restoring workflow.
- `tests/ui/test_ui_smoke.py`: Qt Application instantiation, theme loading, and multi-page routing.

## 2. Running Automated Tests

```bash
# Run entire test suite
pytest -v

# Run only security tests
pytest tests/security/ -v

# Run only integration tests
pytest tests/integration/ -v
```
