"""Main application entry point for Neon Eternal.

Initializes DPI awareness, single-instance mutex, logging, configuration,
and the Qt event loop with clean shutdown hooks.
"""

from __future__ import annotations
import os
import subprocess
import sys
from pathlib import Path

# Ensure src/ is on sys.path for direct script execution
_SRC_DIR = Path(__file__).resolve().parent.parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from PyQt6.QtCore import QCoreApplication
from PyQt6.QtWidgets import QApplication, QMessageBox

from neon_eternal.core.dpi import init_dpi_awareness
from neon_eternal.core.logger import setup_logging, get_logger
from neon_eternal.core.paths import get_appdata_dir, get_log_file_path, get_settings_file_path
from neon_eternal.core.config import load_settings, save_settings, AppSettings
from neon_eternal.core.single_instance import SingleInstanceGuard
from neon_eternal.core.taskbar_watchdog import TaskbarWatchdogThread
from neon_eternal.win32.taskbar import show_taskbar, hide_taskbar, is_taskbar_visible
from neon_eternal.win32.hotkey import GlobalHotkeyManager, MOD_CONTROL, MOD_ALT
from neon_eternal.core.wallpaper_manager import WallpaperManager
from neon_eternal.ui.tray import SystemTrayController
from neon_eternal.ui.island import DynamicIslandWindow
from neon_eternal.ui.settings_window import SettingsWindow

logger = get_logger("NeonEternal.Main")


def install_exception_hook() -> None:
    """Ensure any unhandled exception gets logged to the rotating log file."""
    def excepthook(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        logger.critical("Unhandled top-level exception:", exc_info=(exc_type, exc_value, exc_traceback))

    sys.excepthook = excepthook


class NeonEternalApplication:
    """Application supervisor coordinating lifecycle and components."""

    def __init__(self, qapp: QApplication) -> None:
        self.qapp = qapp
        self.settings: AppSettings = load_settings()
        self.tray = SystemTrayController()
        self.island = DynamicIslandWindow(self.settings)

        # Hotkey Manager
        self.hotkey_mgr = GlobalHotkeyManager(self.qapp)

        # In-process Watchdog Thread
        self.watchdog_thread = TaskbarWatchdogThread(
            interval_sec=self.settings.taskbar.watchdog_interval_sec
        )

        # Subprocess Watchdog
        self._watchdog_proc: subprocess.Popen | None = None

        # Wallpaper Manager
        self.wallpaper_mgr = WallpaperManager(self.settings)

        # Settings Window
        self.settings_window = SettingsWindow(self.settings, self.wallpaper_mgr)

        self._wire_signals()
        self._init_hotkeys()
        self._launch_watchdog_subprocess()

    def _wire_signals(self) -> None:
        self.tray.exit_requested.connect(self.shutdown)
        self.tray.restore_taskbar_requested.connect(self._on_restore_taskbar)
        self.tray.toggle_notch_requested.connect(self._on_toggle_notch)
        self.tray.open_settings_requested.connect(self._on_open_settings)
        self.tray.pause_live_wallpaper_requested.connect(self._on_pause_live_wallpaper)
        self.island.taskbar_toggle_requested.connect(self.toggle_taskbar)
        self.island.open_settings_requested.connect(self._on_open_settings)
        self.settings_window.settings_applied.connect(self._on_settings_applied)
        self.settings_window.settings_saved.connect(self._on_settings_saved)
        self.wallpaper_mgr.mode_changed.connect(self.island.set_wallpaper_status)
        self.watchdog_thread.taskbar_restored_by_safety.connect(self._on_safety_restored)
        self.qapp.aboutToQuit.connect(self._on_about_to_quit)

    def _init_hotkeys(self) -> None:
        """Register global Ctrl+Alt+T emergency hotkey."""
        HOTKEY_ID_TASKBAR = 1001
        VK_T = 0x54  # Virtual key code for 'T'
        success = self.hotkey_mgr.register_hotkey(
            hotkey_id=HOTKEY_ID_TASKBAR,
            modifiers=MOD_CONTROL | MOD_ALT,
            vk_code=VK_T,
            callback=self.toggle_taskbar,
        )
        if success:
            logger.info("Emergency Taskbar hotkey (Ctrl+Alt+T) successfully registered.")
        else:
            logger.warning("Could not register Ctrl+Alt+T hotkey (conflict with another app?).")

    def _launch_watchdog_subprocess(self) -> None:
        """Launch detached watchdog subprocess monitoring our PID."""
        try:
            current_pid = os.getpid()
            # DETACHED_PROCESS = 0x00000008, CREATE_NO_WINDOW = 0x08000000
            creation_flags = 0x00000008 | 0x08000000
            self._watchdog_proc = subprocess.Popen(
                [sys.executable, "-m", "neon_eternal.core.watchdog", str(current_pid)],
                cwd=str(_SRC_DIR),
                creationflags=creation_flags,
            )
            logger.info("Watchdog safety subprocess launched (PID: %s).", self._watchdog_proc.pid)
        except Exception as e:
            logger.error("Failed to launch watchdog subprocess: %s", e)

    def toggle_taskbar(self) -> None:
        """Toggle Windows taskbar visibility with safety logging and tray feedback."""
        if self.settings.taskbar.hidden:
            self._on_restore_taskbar()
        else:
            logger.info("User requested hiding Windows taskbar.")
            success = hide_taskbar()
            self.settings.taskbar.hidden = True
            self.watchdog_thread.set_should_be_hidden(True)
            self.tray.update_icon(taskbar_hidden=True)
            self.island.set_taskbar_state(True)
            self.tray.show_message("Neon Eternal", "Taskbar hidden. Press Ctrl+Alt+T to restore at any time.")
            save_settings(self.settings)

    def _on_restore_taskbar(self) -> None:
        logger.info("Taskbar restore requested.")
        show_taskbar()
        self.settings.taskbar.hidden = False
        self.watchdog_thread.set_should_be_hidden(False)
        self.tray.update_icon(taskbar_hidden=False)
        self.island.set_taskbar_state(False)
        self.tray.show_message("Neon Eternal", "Taskbar restored.")
        save_settings(self.settings)

    def _on_safety_restored(self, reason: str) -> None:
        logger.warning("Safety watchdog restored taskbar: %s", reason)
        self.tray.update_icon(taskbar_hidden=False)
        self.island.set_taskbar_state(False)
        self.tray.show_message("Neon Eternal - Safety Guard", f"Taskbar restored: {reason}")

    def _on_toggle_notch(self) -> None:
        if self.island.isVisible():
            self.island.hide()
            self.settings.notch.enabled = False
            self.tray.show_message("Neon Eternal", "Dynamic Island hidden.")
        else:
            self.island.show()
            self.settings.notch.enabled = True
            self.tray.show_message("Neon Eternal", "Dynamic Island displayed.")
        save_settings(self.settings)

    def _on_open_settings(self) -> None:
        logger.info("Opening Settings window.")
        self.settings_window.show()
        self.settings_window.raise_()
        self.settings_window.activateWindow()

    def _on_settings_applied(self, preview_settings: AppSettings) -> None:
        logger.info("Settings applied live preview.")
        if preview_settings.taskbar.hidden != self.settings.taskbar.hidden:
            if preview_settings.taskbar.hidden:
                hide_taskbar()
            else:
                show_taskbar()

    def _on_settings_saved(self, new_settings: AppSettings) -> None:
        logger.info("Settings saved and committed.")
        self.island.reposition()
        if new_settings.notch.enabled and not self.island.isVisible():
            self.island.show()
        elif not new_settings.notch.enabled and self.island.isVisible():
            self.island.hide()

    def _on_pause_live_wallpaper(self) -> None:
        """Toggle pause/resume for live wallpaper from tray."""
        if self.wallpaper_mgr.live_ctrl.is_playing:
            self.wallpaper_mgr.live_ctrl.pause()
            self.tray.action_pause_wallpaper.setText("▶️ Resume Live Wallpaper")
            self.tray.show_message("Neon Eternal", "Live wallpaper paused.")
        else:
            self.wallpaper_mgr.live_ctrl.resume()
            self.tray.action_pause_wallpaper.setText("⏸️ Pause Live Wallpaper")
            self.tray.show_message("Neon Eternal", "Live wallpaper resumed.")

    def _on_about_to_quit(self) -> None:
        logger.info("Application aboutToQuit signal received. Finalizing...")
        self.cleanup()

    def cleanup(self) -> None:
        """Comprehensive fail-safe cleanup."""
        # 1. Always restore taskbar
        show_taskbar()
        # 2. Stop live wallpaper and restore desktop
        if hasattr(self, "wallpaper_mgr"):
            self.wallpaper_mgr.stop_all()
        # 3. Stop in-process watchdog
        if hasattr(self, "watchdog_thread"):
            self.watchdog_thread.stop()
        # 4. Unregister hotkeys
        if hasattr(self, "hotkey_mgr"):
            self.hotkey_mgr.unregister_all()
        # 5. Hide overlay and settings
        if hasattr(self, "settings_window"):
            self.settings_window.close()
        if hasattr(self, "island"):
            self.island.hide()
        # 6. Clean up watchdog subprocess
        if self._watchdog_proc and self._watchdog_proc.poll() is None:
            try:
                self._watchdog_proc.terminate()
            except Exception:
                pass

    def start(self) -> None:
        """Start the application and display tray icon and notch."""
        self.tray.show()
        self.watchdog_thread.start()

        if self.settings.notch.enabled:
            self.island.show()
            logger.info("Dynamic Island overlay displayed at top-center.")

        # Restore saved wallpaper mode
        self.wallpaper_mgr.restore_saved_mode()

        if self.settings.general.first_run:
            self.tray.show_message(
                "Neon Eternal Running",
                "Neon Eternal is docked in your system tray. Click to manage.",
            )
            self.settings.general.first_run = False
            save_settings(self.settings)

    def shutdown(self) -> None:
        """Gracefully terminate the application."""
        logger.info("Initiating graceful shutdown...")
        self.cleanup()
        self.qapp.quit()


def main() -> int:
    # 1. Initialize DPI awareness before creating QApplication
    init_dpi_awareness()

    # 2. Initialize Logging
    setup_logging()
    install_exception_hook()
    logger.info("Starting Neon Eternal v1.0.0 (Python %s)", sys.version.split()[0])
    logger.info("AppData directory: %s", get_appdata_dir())
    logger.info("Log file: %s", get_log_file_path())
    logger.info("Settings file: %s", get_settings_file_path())

    # 3. Create Qt Application
    app = QApplication(sys.argv)
    app.setApplicationName("NeonEternal")
    app.setApplicationDisplayName("Neon Eternal")
    app.setOrganizationName("NeonEternal")
    app.setQuitOnLastWindowClosed(False)

    # 4. Check Single Instance Guard
    single_guard = SingleInstanceGuard()
    if not single_guard.acquire():
        logger.warning("Another instance of Neon Eternal is already running. Exiting.")
        # If running interactively, show quick warning
        msg_box = QMessageBox()
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setWindowTitle("Neon Eternal")
        msg_box.setText("Neon Eternal is already running in the background.\nCheck your system tray.")
        msg_box.exec()
        return 0

    # 5. Initialize application supervisor
    try:
        neon_app = NeonEternalApplication(app)
        neon_app.start()
        exit_code = app.exec()
    finally:
        single_guard.release()
        logger.info("Neon Eternal exited cleanly with code %d.", exit_code if 'exit_code' in locals() else 0)

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
