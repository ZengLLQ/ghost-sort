"""Resource and asset path resolution across development and PyInstaller environments."""
from __future__ import annotations

import sys
from pathlib import Path


def get_resource_path(relative_path: str | Path) -> Path:
    """
    Resolve resource path across development and PyInstaller frozen executable environments.

    Search precedence:
    1. PyInstaller extraction directory (sys._MEIPASS)
    2. Repository root (relative to src/ghostsort/utils)
    3. Current working directory
    """
    rel_path = Path(relative_path)

    # 1. Check PyInstaller bundle root
    if hasattr(sys, "_MEIPASS"):
        meipass_candidate = Path(sys._MEIPASS) / rel_path
        if meipass_candidate.exists():
            return meipass_candidate

    # 2. Check repository root: this file is at src/ghostsort/utils/resource_paths.py
    # 4 levels up: utils -> ghostsort -> src -> root
    repo_root = Path(__file__).resolve().parent.parent.parent.parent
    repo_candidate = repo_root / rel_path
    if repo_candidate.exists():
        return repo_candidate

    # 3. Check CWD
    cwd_candidate = Path.cwd() / rel_path
    if cwd_candidate.exists():
        return cwd_candidate

    # Return expected location under repo root even if missing
    return repo_candidate
