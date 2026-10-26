"""Unit tests for streaming hashing."""
import hashlib
from ghostsort.filesystem.hashing import compute_sample_hash, compute_sha256_streaming


def test_streaming_sha256(tmp_path):
    test_file = tmp_path / "data.bin"
    content = b"GhostSort Streaming Integrity Test" * 5000
    test_file.write_bytes(content)

    expected_hash = hashlib.sha256(content).hexdigest()
    computed_hash, is_stable = compute_sha256_streaming(test_file)

    assert is_stable is True
    assert computed_hash == expected_hash


def test_sample_hash(tmp_path):
    test_file = tmp_path / "sample.bin"
    content = b"A" * 100000
    test_file.write_bytes(content)

    sample = compute_sample_hash(test_file)
    expected_sample = hashlib.sha256(content[:65536]).hexdigest()
    assert sample == expected_sample
