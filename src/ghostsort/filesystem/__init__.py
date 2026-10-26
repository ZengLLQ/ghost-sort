"""GhostSort filesystem abstraction and operations layer."""
from ghostsort.filesystem.hashing import compute_sample_hash, compute_sha256_streaming
from ghostsort.filesystem.operations import FileOperationExecutor
from ghostsort.filesystem.path_policy import is_cross_volume, normalize_path, to_extended_path
from ghostsort.filesystem.recovery import RecoveryManager
from ghostsort.filesystem.scanner import FolderScanner
from ghostsort.filesystem.signatures import detect_signature, verify_signature_match

__all__ = [
    "compute_sample_hash",
    "compute_sha256_streaming",
    "FileOperationExecutor",
    "normalize_path",
    "to_extended_path",
    "is_cross_volume",
    "RecoveryManager",
    "FolderScanner",
    "detect_signature",
    "verify_signature_match",
]
