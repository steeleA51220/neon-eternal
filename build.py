"""Build automation script for Neon Eternal.

Executes PyInstaller onedir compilation and wraps the output in an Inno Setup installer.
Outputs:
  1. dist/NeonEternal/NeonEternal.exe (standalone onedir folder)
  2. dist_installer/NeonEternal_Setup_v1.0.exe (standalone installer)
"""

from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent


def find_iscc() -> Path | None:
    """Find Inno Setup compiler executable."""
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "InnoSetup6" / "ISCC.exe",
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def run_pyinstaller() -> bool:
    """Build onedir distribution with PyInstaller."""
    print("=== Step 1: Running PyInstaller onedir build ===")
    spec_file = ROOT_DIR / "NeonEternal.spec"
    if not spec_file.exists():
        print(f"ERROR: Spec file not found at {spec_file}")
        return False

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        str(spec_file),
        "--noconfirm",
        "--clean",
    ]
    print(f"Command: {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=str(ROOT_DIR))
    if res.returncode != 0:
        print(f"ERROR: PyInstaller build failed with exit code {res.returncode}")
        return False

    exe_path = ROOT_DIR / "dist" / "NeonEternal" / "NeonEternal.exe"
    if not exe_path.exists():
        print(f"ERROR: Expected executable not found at {exe_path}")
        return False

    print(f"SUCCESS: PyInstaller onedir built at: {exe_path}")
    return True


def run_innosetup() -> bool:
    """Compile Inno Setup installer."""
    print("\n=== Step 2: Compiling Inno Setup Installer ===")
    iscc = find_iscc()
    if not iscc:
        print("ERROR: Inno Setup compiler (ISCC.exe) not found.")
        return False

    iss_file = ROOT_DIR / "installer" / "NeonEternal.iss"
    if not iss_file.exists():
        print(f"ERROR: ISS script not found at {iss_file}")
        return False

    cmd = [str(iscc), str(iss_file)]
    print(f"Command: {' '.join(cmd)}")
    res = subprocess.run(cmd, cwd=str(ROOT_DIR / "installer"))
    if res.returncode != 0:
        print(f"ERROR: Inno Setup compilation failed with exit code {res.returncode}")
        return False

    installer_path = ROOT_DIR / "dist_installer" / "NeonEternal_Setup_v1.0.exe"
    if not installer_path.exists():
        print(f"ERROR: Expected installer not found at {installer_path}")
        return False

    size_mb = installer_path.stat().st_size / (1024 * 1024)
    print(f"SUCCESS: Installer generated at: {installer_path} ({size_mb:.2f} MB)")
    return True


def main() -> int:
    print("--- Starting Neon Eternal Packaging Pipeline ---")
    if not run_pyinstaller():
        return 1

    if not run_innosetup():
        return 1

    print("\n=======================================================")
    print("  NEON ETERNAL PACKAGING COMPLETED SUCCESSFULLY!")
    print("  Installer: dist_installer/NeonEternal_Setup_v1.0.exe")
    print("=======================================================")
    return 0


if __name__ == "__main__":
    sys.exit(main())
