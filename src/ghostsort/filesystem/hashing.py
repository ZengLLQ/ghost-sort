"""Streaming file hashing and fingerprinting."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Optional, Tuple

from ghostsort.domain.policies import (
    MAX_SAMPLE_HASH_SIZE_BYTES,
    STREAMING_CHUNK_SIZE_BYTES,
)


def compute_sample_hash(file_path: Path | str) -> Optional[str]:
    """Compute a fast preliminary hash over the first 64 KB of the file."""
    try:
        with open(file_path, "rb") as f:
            chunk = f.read(MAX_SAMPLE_HASH_SIZE_BYTES)
            if not chunk:
                return hashlib.sha256(b"").hexdigest()
            return hashlib.sha256(chunk).hexdigest()
    except Exception:
        return None


def compute_sha256_streaming(file_path: Path | str) -> Tuple[Optional[str], bool]:
    """
    Compute full SHA-256 hash using streaming buffer.
    Verifies that the file was not modified during the hash operation.
    Returns: (sha256_hex, is_stable)
    """
    try:
        stat_before = os.stat(file_path)
        hasher = hashlib.sha256()

        with open(file_path, "rb") as f:
            while True:
                buf = f.read(STREAMING_CHUNK_SIZE_BYTES)
                if not buf:
                    break
                hasher.update(buf)

        stat_after = os.stat(file_path)
        is_stable = (stat_before.st_mtime == stat_after.st_mtime and stat_before.st_size == stat_after.st_size)
        return hasher.hexdigest(), is_stable
    except Exception:
        return None, False
