"""Platform diagnostics and Windows environment information."""
from __future__ import annotations

import platform
import sys


def get_platform_summary() -> dict:
    """Return dictionary of platform and runtime diagnostics."""
    return {
        "os": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "python_version": sys.version,
        "is_64bit": sys.maxsize > 2**32,
        "is_windows": sys.platform == "win32",
    }
