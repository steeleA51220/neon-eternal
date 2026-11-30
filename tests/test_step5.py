"""Verification tests for Neon Eternal Step 5 (Dynamic Island Expanded Control Center)."""

import os
import sys
from pathlib import Path

# Add src to sys.path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

from PyQt6.QtWidgets import QApplication

from neon_eternal.core.config import AppSettings
from neon_eternal.win32.audio import AudioController
from neon_eternal.win32.media import MediaController
from neon_eternal.ui.widgets.quick_toggle import NeonToggleSwitch
from neon_eternal.ui.widgets.volume_slider import VolumeControlWidget
from neon_eternal.ui.widgets.quick_actions import QuickActionsWidget
from neon_eternal.ui.widgets.media_card import MediaCardWidget
from neon_eternal.ui.widgets.shortcuts_grid import ShortcutsGridWidget
from neon_eternal.ui.island import DynamicIslandWindow, IslandState


def test_audio_controller():
    audio = AudioController()
    vol = audio.get_volume()
    assert 0.0 <= vol <= 1.0, f"Volume out of range: {vol}"
    muted = audio.is_muted()
    assert isinstance(muted, bool)
    print(f"PASS: AudioController - Master Volume: {int(vol * 100)}%, Muted: {muted}")


def test_media_controller():
    media = MediaController()
    # Test virtual key events dispatch cleanly without raising
    res1 = media.play_pause()
    res2 = media.next_track()
    res3 = media.previous_track()
    assert all([res1, res2, res3]), "Media controller key dispatch failed"
    print("PASS: MediaController virtual key events dispatched successfully.")


def test_ui_widgets():
    app = QApplication.instance() or QApplication([])

    # 1. Toggle switch
    sw = NeonToggleSwitch(checked=False)
    assert sw.is_checked() is False
    sw.set_checked(True, animate=False)
    assert sw.is_checked() is True
    print("PASS: NeonToggleSwitch state transition.")

    # 2. Volume control
    vol_widget = VolumeControlWidget()
    assert vol_widget.slider.value() >= 0
    print("PASS: VolumeControlWidget slider initialized.")

    # 3. Quick actions
    qa = QuickActionsWidget()
    assert qa.btn_wifi.text() == "📶 Wi-Fi"
    assert "🔋" in qa.btn_battery.text() or "⚡" in qa.btn_battery.text()
    print(f"PASS: QuickActionsWidget loaded (Battery text: {qa.btn_battery.text()}).")

    # 4. Media card
    mc = MediaCardWidget()
    assert mc.btn_play is not None
    print("PASS: MediaCardWidget loaded.")

    # 5. Shortcuts grid
    sg = ShortcutsGridWidget()
    assert sg.layout().count() >= 4
    print("PASS: ShortcutsGridWidget loaded.")


def test_expanded_island_integration():
    app = QApplication.instance() or QApplication([])

    settings = AppSettings()
    island = DynamicIslandWindow(settings)

    # Verify child components inside expanded container
    assert hasattr(island, "switch_taskbar")
    assert hasattr(island, "volume_ctrl")
    assert hasattr(island, "quick_actions")
    assert hasattr(island, "media_card")
    assert hasattr(island, "shortcuts_grid")
    assert hasattr(island, "btn_wp_status")

    # Test expanding
    island.show()
    island.expand()
    assert island.island_state in (IslandState.EXPANDING, IslandState.EXPANDED)
    assert not island.expanded_container.isHidden()
    print("PASS: DynamicIslandWindow expanded control center displayed.")

    # Test taskbar toggle update
    island.set_taskbar_state(True)
    assert island.switch_taskbar.is_checked() is True
    island.set_taskbar_state(False)
    assert island.switch_taskbar.is_checked() is False
    print("PASS: DynamicIslandWindow taskbar switch sync.")

    # Clean up
    island.hide()
    island.close()
    print("PASS: DynamicIslandWindow cleanup.")


if __name__ == "__main__":
    print("--- Running Step 5 Verification Suite ---")
    app = QApplication.instance() or QApplication([])
    test_audio_controller()
    test_media_controller()
    test_ui_widgets()
    test_expanded_island_integration()
    print("ALL STEP 5 TESTS PASSED SUCCESSFULLY!")
