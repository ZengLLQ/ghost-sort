"""Security tests for path traversal, root escape, and cycle detection."""
import pytest
from pathlib import Path
from ghostsort.domain.errors import PathTraversalError, SafetyError
from ghostsort.safety.validator import PathValidator


def test_path_traversal_outside_root(tmp_path):
    approved_root = tmp_path / "approved"
    approved_root.mkdir()

    outside_file = tmp_path / "secret.txt"
    outside_file.write_text("classified")

    # Attempt to validate a path traversing outside approved root
    with pytest.raises(PathTraversalError):
        PathValidator.validate_source_path(outside_file, allowed_roots=[approved_root])


def test_prefix_trick_boundary_check(tmp_path):
    root_a = tmp_path / "folder"
    root_b = tmp_path / "folder_evil"
    root_a.mkdir()
    root_b.mkdir()

    file_in_evil = root_b / "malicious.txt"
    file_in_evil.write_text("evil")

    # A string startswith check would fail; PathValidator must reject!
    assert not PathValidator.is_descendant_of(file_in_evil, root_a)


def test_cycle_detection(tmp_path):
    parent = tmp_path / "project"
    parent.mkdir()
    child = parent / "nested"
    child.mkdir()

    # Moving parent into its child creates an infinite cycle
    assert PathValidator.check_cycle(parent, child) is True

    # Sibling move is not a cycle
    sibling = tmp_path / "other"
    assert PathValidator.check_cycle(parent, sibling) is False
