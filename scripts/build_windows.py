"""Automated build script for packaging GhostSort into standalone Windows executable."""
import os
import subprocess
import sys
from pathlib import Path


def build():
    root = Path(__file__).parent.parent.resolve()
    os.chdir(root)

    print("=== GhostSort Windows Standalone Build ===")
    spec_file = root / "packaging" / "ghostsort.spec"
    dist_dir = root / "dist"
    build_dir = root / "build"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--distpath",
        str(dist_dir),
        "--workpath",
        str(build_dir),
        str(spec_file),
    ]

    print(f"Executing: {' '.join(cmd)}")
    res = subprocess.run(cmd)

    if res.returncode == 0:
        exe_path = dist_dir / "GhostSort.exe"
        print(f"\n[SUCCESS] Standalone executable produced at:\n{exe_path}")
    else:
        print(f"\n[FAILURE] Build failed with exit code {res.returncode}")
        sys.exit(res.returncode)


if __name__ == "__main__":
    build()
