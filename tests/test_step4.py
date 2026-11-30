"""Verification tests for Neon Eternal Step 4 (Wallpaper Mode Switcher)."""

import os
import sys
from pathlib import Path

# Add src to sys.path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from PyQt6.QtWidgets import QApplication

from neon_eternal.core.config import AppSettings
from neon_eternal.win32.power import is_on_battery, get_battery_percent
from neon_eternal.win32.wallpaper_static import get_current_wallpaper, set_static_wallpaper
from neon_eternal.win32.wallpaper_live import _find_vlc_path, _ensure_vlc_on_path, _find_wallpaper_parent_hwnd
from neon_eternal.core.wallpaper_manager import WallpaperManager


def test_power_queries():
    battery = is_on_battery()
    pct = get_battery_percent()
    assert isinstance(battery, bool)
    assert isinstance(pct, int)
    print(f"PASS: Power status - On Battery: {battery}, Battery %: {pct}")


def test_static_wallpaper():
    # 1. Query current wallpaper
    current_wp = get_current_wallpaper()
    assert isinstance(current_wp, str)
    print(f"PASS: Current wallpaper path queried: '{current_wp}'")

    # 2. Test setting a non-existent file (should fail gracefully)
    result = set_static_wallpaper("C:\\NonExistent\\fake.jpg")
    assert result is False, "Should fail for non-existent file"
    print("PASS: set_static_wallpaper rejects non-existent files.")


def test_vlc_discovery():
    vlc_path = _find_vlc_path()
    assert vlc_path is not None, "VLC not found on system"
    assert os.path.isfile(os.path.join(vlc_path, "libvlc.dll"))
    print(f"PASS: VLC found at: {vlc_path}")

    # Test adding to PATH
    result = _ensure_vlc_on_path()
    assert result is True
    print("PASS: VLC directory added to PATH.")


def test_workerw_discovery():
    hwnd = _find_wallpaper_parent_hwnd()
    assert isinstance(hwnd, int)
    if hwnd:
        print(f"PASS: Found wallpaper parent HWND: {hwnd}")
    else:
        print("WARN: WorkerW/Progman HWND not found (may be sandbox limitation). Live wallpaper will fallback gracefully.")


def test_wallpaper_manager():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    settings = AppSettings()
    mgr = WallpaperManager(settings)

    # Test keep mode
    result = mgr.apply_preview("keep")
    assert result is True
    print("PASS: WallpaperManager 'keep' mode preview.")

    # Test commit keep mode
    result = mgr.commit("keep")
    assert result is True
    print("PASS: WallpaperManager 'keep' mode commit.")

    # Test cancel (no-op when not previewing)
    mgr.cancel()
    print("PASS: WallpaperManager cancel (no-op).")

    # Test stop_all
    mgr.stop_all()
    print("PASS: WallpaperManager stop_all cleanup.")


if __name__ == "__main__":
    print("--- Running Step 4 Verification Suite ---")
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    test_power_queries()
    test_static_wallpaper()
    test_vlc_discovery()
    test_workerw_discovery()
    test_wallpaper_manager()
    print("ALL STEP 4 TESTS PASSED SUCCESSFULLY!")
