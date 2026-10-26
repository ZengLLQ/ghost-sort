"""Recursive filesystem scanner for GhostSort inventory."""
from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Callable, Generator, List, Optional, Set

from ghostsort.domain.models import FileRecord
from ghostsort.filesystem.path_policy import to_extended_path
from ghostsort.safety.protected_paths import is_path_protected
from ghostsort.safety.validator import PathValidator


class FolderScanner:
    """Enumerate files safely within approved root directories."""

    def __init__(
        self,
        root_paths: List[str | Path],
        recursive: bool = True,
        follow_symlinks: bool = False,
        excluded_folder_names: Optional[Set[str]] = None,
        excluded_extensions: Optional[Set[str]] = None,
        max_file_size_bytes: int = 500 * 1024 * 1024,
        cancel_check: Optional[Callable[[], bool]] = None
    ):
        self.root_paths = [Path(p).resolve() for p in root_paths]
        self.recursive = recursive
        self.follow_symlinks = follow_symlinks
        self.excluded_folders = {f.lower() for f in (excluded_folder_names or set())}
        self.excluded_extensions = {e.lower() for e in (excluded_extensions or set())}
        self.max_file_size_bytes = max_file_size_bytes
        self.cancel_check = cancel_check or (lambda: False)

    def scan(self) -> Generator[FileRecord, None, None]:
        """Generator yielding FileRecords for discovered files across root paths."""
        visited_dirs: Set[str] = set()

        for root in self.root_paths:
            if self.cancel_check():
                break

            if not root.exists() or not root.is_dir():
                continue

            if is_path_protected(root):
                continue

            extended_root = to_extended_path(root)

            for dirpath, dirnames, filenames in os.walk(
                extended_root,
                topdown=True,
                followlinks=self.follow_symlinks
            ):
                if self.cancel_check():
                    break

                curr_dir = Path(dirpath).resolve()
                curr_dir_str = str(curr_dir).lower()

                # Loop prevention
                if curr_dir_str in visited_dirs:
                    dirnames.clear()
                    continue
                visited_dirs.add(curr_dir_str)

                # Filter out excluded directory names in-place
                dirnames[:] = [
                    d for d in dirnames
                    if d.lower() not in self.excluded_folders
                    and not is_path_protected(curr_dir / d)
                    and (self.recursive or False)
                ]

                for fname in filenames:
                    if self.cancel_check():
                        break

                    fpath = curr_dir / fname
                    ext = fpath.suffix.lower()

                    if ext in self.excluded_extensions:
                        continue

                    # Safety check on symlinks
                    if fpath.is_symlink() and not self.follow_symlinks:
                        continue

                    try:
                        stat = fpath.stat()
                        size = stat.st_size
                        if size > self.max_file_size_bytes:
                            # Skip files exceeding user max size limit
                            continue

                        yield FileRecord(
                            id=str(uuid.uuid4()),
                            path=str(fpath),
                            name=fname,
                            extension=ext,
                            size_bytes=size,
                            created_at=stat.st_ctime,
                            modified_at=stat.st_mtime,
                        )
                    except (PermissionError, FileNotFoundError, OSError):
                        # Safely skip unreadable or disappearing files
                        continue
