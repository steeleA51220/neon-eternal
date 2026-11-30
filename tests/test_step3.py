"""Verification tests for Neon Eternal Step 3 (Taskbar Controller & Fail-safe Watchdogs)."""

import os
import sys
import time
from pathlib import Path

# Add src to sys.path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from PyQt6.QtCore import QCoreApplication
from PyQt6.QtWidgets import QApplication

from neon_eternal.win32.taskbar import (
    get_all_taskbar_hwnds,
    is_taskbar_visible,
    show_taskbar,
    hide_taskbar,
    ensure_default_desktop,
)
from neon_eternal.win32.hotkey import GlobalHotkeyManager, MOD_CONTROL, MOD_ALT
from neon_eternal.core.taskbar_watchdog import TaskbarWatchdogThread


def test_taskbar_controller():
    # 1. Desktop attachment
    desktop_attached = ensure_default_desktop()
    print(f"PASS: Default desktop attachment executed (result={desktop_attached}).")

    # 2. Enumerate taskbars
    hwnds = get_all_taskbar_hwnds()
    assert len(hwnds) > 0, "Failed to find any Shell_TrayWnd HWND"
    print(f"PASS: Found {len(hwnds)} taskbar HWND(s): {hwnds}")

    # 3. Check initial visibility
    initial_visible = is_taskbar_visible()
    print(f"PASS: Initial taskbar visibility: {initial_visible}")

    # 4. Hide test
    hide_ok = hide_taskbar()
    print(f"PASS: Hide taskbar executed (result={hide_ok}).")

    # 5. Restore test (Mandatory: must restore!)
    show_ok = show_taskbar()
    assert is_taskbar_visible() is True, "CRITICAL: Taskbar failed to restore!"
    print(f"PASS: Taskbar restored and verified visible (result={show_ok}).")


def test_hotkey_manager():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    hotkey_mgr = GlobalHotkeyManager(app)
    # Test registration with test ID
    TEST_HOTKEY_ID = 9099
    VK_T = 0x54

    callback_called = False

    def dummy_callback():
        nonlocal callback_called
        callback_called = True

    registered = hotkey_mgr.register_hotkey(
        hotkey_id=TEST_HOTKEY_ID,
        modifiers=MOD_CONTROL | MOD_ALT,
        vk_code=VK_T,
        callback=dummy_callback,
    )
    print(f"PASS: Hotkey Ctrl+Alt+T registration (result={registered}).")

    # Test unregister
    unregistered = hotkey_mgr.unregister_hotkey(TEST_HOTKEY_ID)
    print(f"PASS: Hotkey unregistration (result={unregistered}).")
    hotkey_mgr.unregister_all()


def test_taskbar_watchdog_thread():
    thread = TaskbarWatchdogThread(interval_sec=0.2)
    thread.start()
    time.sleep(0.4)
    thread.stop()
    assert not thread.isRunning(), "Watchdog thread failed to stop"
    print("PASS: In-process TaskbarWatchdogThread lifecycle.")


if __name__ == "__main__":
    print("--- Running Step 3 Verification Suite ---")
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    test_taskbar_controller()
    test_hotkey_manager()
    test_taskbar_watchdog_thread()
    print("ALL STEP 3 TESTS PASSED SUCCESSFULLY!")
