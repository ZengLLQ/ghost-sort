"""Path conventions and platform policies for Windows."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def normalize_path(path: Path | str) -> str:
    """Normalize path into standard forward-slash or resolved absolute format."""
    p = Path(path).resolve()
    return str(p)


def is_cross_volume(source: Path | str, destination: Path | str) -> bool:
    """True if source and destination are located on different drive letters / mount points."""
    src_drive = os.path.splitdrive(str(Path(source).resolve()))[0].upper()
    dst_drive = os.path.splitdrive(str(Path(destination).resolve()))[0].upper()
    return src_drive != dst_drive


def to_extended_path(path: Path | str) -> str:
    """Add Windows extended-length prefix (\\\\?\\) if needed on Windows."""
    p_str = str(Path(path).resolve())
    if sys.platform == "win32" and len(p_str) >= 240 and not p_str.startswith("\\\\?\\"):
        return f"\\\\?\\{p_str}"
    return p_str
