"""Centralized path validator and safety verification."""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

from ghostsort.domain.errors import (
    PathTraversalError,
    ProtectedPathError,
    SafetyError,
)
from ghostsort.domain.policies import is_valid_windows_filename
from ghostsort.safety.protected_paths import is_path_protected


class PathValidator:
    """Rigorous path safety validator enforcing root boundaries, Windows naming, and OS protections."""

    @classmethod
    def is_descendant_of(cls, target: Path | str, parent_root: Path | str) -> bool:
        """True if target is strictly inside parent_root (not equal to it, and not a prefix trick)."""
        try:
            t_res = Path(target).resolve()
            p_res = Path(parent_root).resolve()
            # Must be relative to p_res and not equal to p_res
            if t_res == p_res:
                return False
            return t_res.is_relative_to(p_res)
        except Exception:
            return False

    @classmethod
    def validate_source_path(cls, path: Path | str, allowed_roots: Optional[List[Path | str]] = None) -> Path:
        """Validate that a source file exists, is not protected, and is within allowed roots."""
        p = Path(path)
        if not p.is_absolute():
            p = p.resolve()

        resolved = p.resolve()

        if not resolved.exists():
            raise SafetyError(f"Source file does not exist: {resolved}")

        if not resolved.is_file():
            raise SafetyError(f"Source path is not a regular file: {resolved}")

        # Check protected locations
        if is_path_protected(resolved):
            raise ProtectedPathError(f"Source file is in a protected system location: {resolved}")

        # Check allowed roots containment
        if allowed_roots:
            contained = any(cls.is_descendant_of(resolved, r) or resolved == Path(r).resolve() for r in allowed_roots)
            if not contained:
                raise PathTraversalError(f"Source path is outside permitted roots: {resolved}")

        return resolved

    @classmethod
    def validate_destination_path(
        cls,
        dest_path: Path | str,
        dest_root: Path | str,
        allow_existing: bool = False
    ) -> Path:
        """Validate destination path integrity, root containment, and Windows naming."""
        d = Path(dest_path)
        r = Path(dest_root).resolve()

        if not d.is_absolute():
            d = (r / d).resolve()
        else:
            d = d.resolve()

        # Check root containment
        if not cls.is_descendant_of(d, r):
            raise PathTraversalError(f"Destination path {d} is not inside target root {r}")

        # Check system protection
        if is_path_protected(d):
            raise ProtectedPathError(f"Destination path targets a protected system directory: {d}")

        # Check each component for Windows naming validity
        rel = d.relative_to(r)
        for part in rel.parts:
            if not is_valid_windows_filename(part):
                raise SafetyError(f"Destination path contains invalid Windows filename component: {part}")

        # Never silently allow overwriting existing unless explicitly permitted
        if not allow_existing and d.exists():
            raise SafetyError(f"Destination path already exists: {d}")

        return d

    @classmethod
    def check_cycle(cls, source: Path | str, destination: Path | str) -> bool:
        """Verify that moving source to destination will not create a directory loop or self-nesting."""
        try:
            s = Path(source).resolve()
            d = Path(destination).resolve()

            if s == d:
                return True
            # Destination cannot be identical to source or inside any descendant of source
            if d == s or s in d.parents:
                return True
            return False
        except Exception:
            return True
