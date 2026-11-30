"""Verification tests for Neon Eternal Step 2 (Dynamic Island & Acrylic Glassmorphism)."""

import os
import sys
from pathlib import Path

# Add src to sys.path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from PyQt6.QtCore import Qt, QRect
from PyQt6.QtWidgets import QApplication

from neon_eternal.core.config import AppSettings
from neon_eternal.win32.acrylic import apply_acrylic_effect
from neon_eternal.win32.monitor import MonitorManager
from neon_eternal.win32.fullscreen import is_any_fullscreen_app_active
from neon_eternal.ui.island import DynamicIslandWindow, IslandState


def test_monitor_manager():
    screen = MonitorManager.get_screen(0)
    assert screen is not None, "Failed to get primary screen"
    geom = MonitorManager.get_screen_geometry(0)
    assert geom.width() > 0 and geom.height() > 0, f"Invalid screen geometry: {geom}"

    rect = MonitorManager.calculate_top_center_rect(width=220, height=34, top_offset=8, monitor_index=0)
    expected_x = geom.x() + (geom.width() - 220) // 2
    assert rect.x() == expected_x, f"Expected X={expected_x}, got {rect.x()}"
    assert rect.y() == geom.y() + 8
    assert rect.width() == 220
    assert rect.height() == 34
    print(f"PASS: MonitorManager positioning calculated top-center at ({rect.x()}, {rect.y()}).")


def test_fullscreen_detection():
    # Safe verification: should return boolean and not raise exceptions
    res = is_any_fullscreen_app_active()
    assert isinstance(res, bool), "Expected boolean from is_any_fullscreen_app_active"
    print(f"PASS: Fullscreen detection executed safely (active={res}).")


def test_island_window_and_acrylic():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])

    settings = AppSettings()
    island = DynamicIslandWindow(settings)

    # Verify Qt Window Flags
    flags = island.windowFlags()
    assert bool(flags & Qt.WindowType.FramelessWindowHint), "Missing FramelessWindowHint"
    assert bool(flags & Qt.WindowType.WindowStaysOnTopHint), "Missing WindowStaysOnTopHint"
    assert bool(flags & Qt.WindowType.Tool), "Missing Tool flag"

    # Verify initial state
    assert island.island_state == IslandState.COLLAPSED

    # Verify Win32 Acrylic on HWND
    island.show()
    hwnd = int(island.winId())
    assert hwnd > 0, "Invalid window handle"
    acrylic_res = apply_acrylic_effect(hwnd, tint_color=(12, 14, 22), alpha=180)
    print(f"PASS: Win32 Acrylic blur application executed (result={acrylic_res}).")

    # Verify expand transition
    island.expand()
    assert island.island_state in (IslandState.EXPANDING, IslandState.EXPANDED)
    assert island.expanded_container.isVisible() is True
    print("PASS: Dynamic Island expand state transition.")

    # Clean up
    island.hide()
    island.close()
    print("PASS: Dynamic Island cleanup.")


if __name__ == "__main__":
    print("--- Running Step 2 Verification Suite ---")
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    test_monitor_manager()
    test_fullscreen_detection()
    test_island_window_and_acrylic()
    print("ALL STEP 2 TESTS PASSED SUCCESSFULLY!")
