"""Verification tests for Neon Eternal Step 1."""

import os
import sys
from pathlib import Path

# Add src to sys.path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from PyQt6.QtCore import QCoreApplication
from PyQt6.QtWidgets import QApplication

from neon_eternal.core.paths import get_appdata_dir, get_log_file_path, get_settings_file_path
from neon_eternal.core.logger import setup_logging, get_logger
from neon_eternal.core.config import load_settings, save_settings, AppSettings
from neon_eternal.core.dpi import init_dpi_awareness
from neon_eternal.core.single_instance import SingleInstanceGuard
from neon_eternal.ui.tray import create_default_tray_pixmap


def test_paths():
    appdata = get_appdata_dir()
    assert "NeonEternal" in str(appdata), f"AppData path mismatch: {appdata}"
    log_file = get_log_file_path()
    assert log_file.name == "neon_eternal.log"
    settings_file = get_settings_file_path()
    assert settings_file.name == "settings.json"
    print("PASS: Paths verification.")


def test_dpi():
    res = init_dpi_awareness()
    print(f"PASS: DPI awareness call executed (result={res}).")


def test_logging():
    setup_logging()
    log = get_logger("TestLogger")
    log.info("Test log entry for Step 1.")
    log_file = get_log_file_path()
    assert log_file.exists(), f"Log file does not exist: {log_file}"
    content = log_file.read_text(encoding="utf-8")
    assert "Test log entry for Step 1." in content, "Log file missing expected message"
    print("PASS: Rotating Logger verification.")


def test_config():
    settings = load_settings()
    assert isinstance(settings, AppSettings)
    assert settings.schema_version == 1
    assert settings.notch.enabled is True
    assert settings.taskbar.hidden is False
    assert settings.wallpaper.mode == "keep"

    # Test modification and atomic save
    settings.notch.accent_color = "#00FFFF"
    save_ok = save_settings(settings)
    assert save_ok is True

    reloaded = load_settings()
    assert reloaded.notch.accent_color == "#00FFFF"
    print("PASS: Pydantic Config load/save/atomic verification.")


def test_single_instance_and_tray():
    # Needs a Q(Core)App instance for QSharedMemory / QPixmap
    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    guard1 = SingleInstanceGuard("TestKey_Step1")
    assert guard1.acquire() is True, "Guard 1 failed to acquire lock"

    guard2 = SingleInstanceGuard("TestKey_Step1")
    assert guard2.acquire() is False, "Guard 2 should have been blocked"

    guard1.release()
    print("PASS: SingleInstanceGuard verification.")

    pixmap = create_default_tray_pixmap(64, taskbar_hidden=False)
    assert not pixmap.isNull(), "Tray pixmap is null"
    pixmap_warn = create_default_tray_pixmap(64, taskbar_hidden=True)
    assert not pixmap_warn.isNull(), "Warning tray pixmap is null"
    print("PASS: Programmatic High-DPI Tray Icon generation.")


if __name__ == "__main__":
    print("--- Running Step 1 Verification Suite ---")
    test_paths()
    test_dpi()
    test_logging()
    test_config()
    test_single_instance_and_tray()
    print("ALL STEP 1 TESTS PASSED SUCCESSFULLY!")
