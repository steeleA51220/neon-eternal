"""Verification tests for Neon Eternal Step 7 (Packaging, Binaries & Standalone Installer)."""

import os
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def test_onedir_executable():
    exe_path = ROOT_DIR / "dist" / "NeonEternal" / "NeonEternal.exe"
    assert exe_path.exists(), f"Executable not found at {exe_path}"
    assert exe_path.stat().st_size > 1_000_000, "Executable is unexpectedly small"

    # Verify PE header
    with open(exe_path, "rb") as f:
        header = f.read(2)
        assert header == b"MZ", "Executable missing standard Windows MZ header"

    print(f"PASS: Standalone NeonEternal.exe verified ({exe_path.stat().st_size / (1024*1024):.2f} MB).")


def test_bundled_vlc_libraries():
    vlc_dir = ROOT_DIR / "dist" / "NeonEternal" / "_internal" / "vlc"
    assert vlc_dir.exists(), f"Bundled VLC directory missing at {vlc_dir}"
    libvlc = vlc_dir / "libvlc.dll"
    assert libvlc.exists(), "libvlc.dll not bundled"
    plugins_dir = vlc_dir / "plugins"
    assert plugins_dir.exists(), "vlc plugins directory not bundled"
    print(f"PASS: Embedded offline VLC runtime verified ({len(list(plugins_dir.glob('**/*.dll')))} plugin DLLs bundled).")


def test_inno_setup_installer():
    installer_path = ROOT_DIR / "dist_installer" / "NeonEternal_Setup_v1.0.exe"
    assert installer_path.exists(), f"Installer not found at {installer_path}"
    size_mb = installer_path.stat().st_size / (1024 * 1024)
    assert size_mb > 10.0, f"Installer size ({size_mb} MB) is unexpectedly small"

    # Verify PE header
    with open(installer_path, "rb") as f:
        header = f.read(2)
        assert header == b"MZ", "Installer missing standard Windows MZ header"

    print(f"PASS: Standalone installer NeonEternal_Setup_v1.0.exe verified ({size_mb:.2f} MB).")


if __name__ == "__main__":
    print("--- Running Step 7 Verification Suite ---")
    test_onedir_executable()
    test_bundled_vlc_libraries()
    test_inno_setup_installer()
    print("ALL STEP 7 TESTS PASSED SUCCESSFULLY!")
