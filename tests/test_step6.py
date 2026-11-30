"""Verification tests for Neon Eternal Step 6 (Settings Window & Preferences Controller)."""

import os
import sys
from pathlib import Path

# Add src to sys.path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from PyQt6.QtWidgets import QApplication

from neon_eternal.core.config import AppSettings, load_settings
from neon_eternal.core.wallpaper_manager import WallpaperManager
from neon_eternal.win32.startup import get_startup_status
from neon_eternal.ui.settings_window import SettingsWindow


def test_startup_registry():
    status = get_startup_status()
    assert isinstance(status, bool)
    print(f"PASS: Startup registry query executed safely (enabled={status}).")


def test_settings_window_tabs_and_population():
    app = QApplication.instance() or QApplication([])

    settings = AppSettings()
    wp_mgr = WallpaperManager(settings)
    win = SettingsWindow(settings, wp_mgr)

    # 1. Verify tabs
    assert win.tabs.count() == 4
    tab_names = [win.tabs.tabText(i) for i in range(4)]
    assert any("Wallpaper" in t for t in tab_names)
    assert any("Dynamic Island" in t for t in tab_names)
    assert any("Taskbar" in t for t in tab_names)
    assert any("General" in t for t in tab_names)
    print(f"PASS: SettingsWindow tabs verified: {tab_names}")

    # 2. Verify widgets populated
    assert win.spn_c_width.value() == settings.notch.collapsed_width
    assert win.spn_e_width.value() == settings.notch.expanded_width
    assert win.chk_notch_enabled.isChecked() == settings.notch.enabled
    print("PASS: SettingsWindow widgets populated from settings.")

    # 3. Test Apply (Live Preview without saving)
    applied_signal_received = False

    def on_applied(s):
        nonlocal applied_signal_received
        applied_signal_received = True

    win.settings_applied.connect(on_applied)
    win.spn_c_width.setValue(260)
    win.on_apply()
    assert applied_signal_received is True
    print("PASS: SettingsWindow Apply action and signal.")

    # 4. Test Cancel (Revert)
    win.spn_c_width.setValue(300)
    win.on_cancel()
    # After cancel, should reload from current settings
    assert win.spn_c_width.value() == settings.notch.collapsed_width
    print("PASS: SettingsWindow Cancel action reverted values.")

    # 5. Test OK (Commit and Save)
    saved_signal_received = False

    def on_saved(s):
        nonlocal saved_signal_received
        saved_signal_received = True

    win.settings_saved.connect(on_saved)
    win.spn_c_width.setValue(240)
    win.on_ok()
    assert saved_signal_received is True
    assert settings.notch.collapsed_width == 240
    print("PASS: SettingsWindow OK commit and save.")

    # Clean up
    win.close()
    wp_mgr.stop_all()


if __name__ == "__main__":
    print("--- Running Step 6 Verification Suite ---")
    app = QApplication.instance() or QApplication([])
    test_startup_registry()
    test_settings_window_tabs_and_population()
    print("ALL STEP 6 TESTS PASSED SUCCESSFULLY!")
