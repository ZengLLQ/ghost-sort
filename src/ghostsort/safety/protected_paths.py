"""Protected Windows paths and locations that GhostSort refuses to mutate."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import List, Set


def get_protected_directories() -> List[Path]:
    """Retrieve normalized system-protected directories for the current Windows host."""
    protected: Set[Path] = set()

    # SystemRoot / Windows dir
    system_root = os.environ.get("SystemRoot") or os.environ.get("windir") or "C:\\Windows"
    protected.add(Path(system_root).resolve())

    # Program Files
    prog_files = os.environ.get("ProgramFiles") or "C:\\Program Files"
    protected.add(Path(prog_files).resolve())
    prog_files_x86 = os.environ.get("ProgramFiles(x86)") or "C:\\Program Files (x86)"
    protected.add(Path(prog_files_x86).resolve())

    # ProgramData
    prog_data = os.environ.get("ProgramData") or "C:\\ProgramData"
    protected.add(Path(prog_data).resolve())

    # Critical AppData and System paths
    app_data = os.environ.get("APPDATA")
    if app_data:
        # Protect system roaming paths and browser profiles
        p = Path(app_data).resolve()
        protected.add(p / "Microsoft")

    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        p = Path(local_app_data).resolve()
        protected.add(p / "Microsoft")
        protected.add(p / "Google" / "Chrome" / "User Data")
        protected.add(p / "Mozilla" / "Firefox" / "Profiles")
        protected.add(p / "BraveSoftware")
        protected.add(p / "Programs")

    user_profile = os.environ.get("USERPROFILE")
    if user_profile:
        p = Path(user_profile).resolve()
        # Protect root of user profile itself, NTUSER.DAT, and credentials
        protected.add(p / "AppData" / "Local" / "Microsoft" / "Credentials")
        protected.add(p / ".ssh")
        protected.add(p / ".aws")
        protected.add(p / ".gnupg")
        protected.add(p / ".azure")
        protected.add(p / ".kube")
        protected.add(p / ".docker")

    # Volume roots themselves (e.g. C:\)
    # Never allow treating C:\ as an organized leaf or moving into drive root blindly
    import string
    for letter in string.ascii_uppercase:
        drive_path = Path(f"{letter}:\\")
        if drive_path.exists():
            protected.add(drive_path.resolve())

    return sorted(list(protected))


def is_drive_root(path: Path) -> bool:
    try:
        r = path.resolve()
        return r == r.parent
    except Exception:
        return False


def is_path_protected(target_path: Path | str) -> bool:
    """Check if target_path is inside or identical to a protected system directory."""
    try:
        resolved = Path(target_path).resolve()
    except Exception:
        return True

    # Target path itself is a drive root (e.g. C:\)
    if is_drive_root(resolved):
        return True

    # Check against all protected roots
    for p_dir in get_protected_directories():
        if is_drive_root(p_dir):
            if resolved == p_dir:
                return True
            continue

        try:
            if resolved == p_dir or p_dir in resolved.parents:
                return True
        except Exception:
            return True

    # Protect files that match Windows system and boot files
    name_lower = resolved.name.lower()
    if name_lower in {
        "ntuser.dat", "ntuser.ini", "bootmgr", "bootnxt", "pagefile.sys",
        "hiberfil.sys", "swapfile.sys", "desktop.ini", "thumbs.db",
        "autorun.inf", "config.sys", "io.sys"
    }:
        return True

    return False
