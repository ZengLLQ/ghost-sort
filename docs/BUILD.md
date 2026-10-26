# GhostSort Build & Packaging Guide

## 1. Prerequisites

- Windows 10 or 11 (64-bit)
- Python 3.11, 3.12, 3.13, or 3.14
- PySide6 6.6+
- PyInstaller 6.5+

## 2. Setting Up Development Environment

```bash
# Install package and dependencies in editable mode
pip install -e ".[dev]"
```

## 3. Building Standalone Windows Executable (.exe)

GhostSort includes an automated build script and a hardened PyInstaller spec file (`packaging/ghostsort.spec`):

```bash
# Execute automated build script
python scripts/build_windows.py
```

The resulting standalone executable will be located at:
`dist/GhostSort.exe`

The binary bundles all required runtime assets, default rules, settings configurations, and font assets, requiring no pre-installed Python runtime on the client machine.
