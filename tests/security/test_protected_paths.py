"""Security tests ensuring critical system and application paths are protected."""
import os
from pathlib import Path
from ghostsort.safety.protected_paths import is_path_protected


def test_windows_system_directories_protected():
    system_root = os.environ.get("SystemRoot", "C:\\Windows")
    assert is_path_protected(system_root)
    assert is_path_protected(f"{system_root}\\System32")
    assert is_path_protected(f"{system_root}\\System32\\calc.exe")


def test_program_files_protected():
    prog_files = os.environ.get("ProgramFiles", "C:\\Program Files")
    assert is_path_protected(prog_files)
    assert is_path_protected(f"{prog_files}\\Common Files")


def test_system_files_protected():
    assert is_path_protected("C:\\bootmgr")
    assert is_path_protected("C:\\pagefile.sys")
    assert is_path_protected("C:\\ntuser.dat")
