"""Unified Wallpaper Manager orchestrating static and live wallpaper modes.

Implements the Apply/OK/Cancel preview pattern:
  - Apply  = live preview (no save to config)
  - OK     = live preview + commit to settings.json
  - Cancel = revert to last-saved state
"""

from __future__ import annotations
from pathlib import Path
from typing import Literal

from PyQt6.QtCore import QObject, pyqtSignal
from neon_eternal.core.logger import get_logger
from neon_eternal.core.config import AppSettings, save_settings
from neon_eternal.win32.wallpaper_static import get_current_wallpaper, set_static_wallpaper
from neon_eternal.win32.wallpaper_live import LiveWallpaperController

logger = get_logger("NeonEternal.Wallpaper.Manager")

WallpaperMode = Literal["keep", "static", "live"]


class WallpaperManager(QObject):
    """Coordinates wallpaper mode switching with live preview and safe rollback."""

    mode_changed = pyqtSignal(str)  # "keep", "static", "live"
    live_status_changed = pyqtSignal(str)  # "playing", "paused", "stopped", "error"

    def __init__(self, settings: AppSettings, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.live_ctrl = LiveWallpaperController(self)
        self.live_ctrl.status_changed.connect(self.live_status_changed.emit)

        # Save last-known state for Cancel/revert
        self._saved_wallpaper_path: str = get_current_wallpaper()
        self._saved_mode: WallpaperMode = settings.wallpaper.mode
        self._saved_static_path: str = settings.wallpaper.static_path
        self._saved_live_path: str = settings.wallpaper.live_path

        self._previewing = False

    def apply_preview(self, mode: WallpaperMode, path: str = "") -> bool:
        """Apply a wallpaper change as a live preview (no save).

        Args:
            mode: "keep", "static", or "live".
            path: File path for static image or video (ignored for "keep").

        Returns:
            True if preview applied successfully.
        """
        self._previewing = True

        # Stop any existing live wallpaper before switching
        if self.live_ctrl.is_playing:
            self.live_ctrl.stop()

        if mode == "keep":
            logger.info("Preview: Keep current wallpaper.")
            self.mode_changed.emit("keep")
            return True

        elif mode == "static":
            if not path:
                logger.warning("No image path provided for static preview.")
                return False
            success = set_static_wallpaper(path)
            if success:
                self.mode_changed.emit("static")
            return success

        elif mode == "live":
            if not path:
                logger.warning("No video path provided for live preview.")
                return False
            success = self.live_ctrl.start(
                video_path=path,
                pause_on_battery=self.settings.wallpaper.pause_on_battery,
                pause_on_fullscreen=self.settings.wallpaper.pause_on_fullscreen,
            )
            if success:
                self.mode_changed.emit("live")
            return success

        return False

    def commit(self, mode: WallpaperMode, path: str = "") -> bool:
        """OK action: apply preview + save to settings.json.

        Args:
            mode: Target wallpaper mode.
            path: File path for the selected wallpaper/video.

        Returns:
            True if commit succeeded.
        """
        # Apply if not already previewing this mode
        success = self.apply_preview(mode, path)
        if not success and mode != "keep":
            return False

        # Update settings
        self.settings.wallpaper.mode = mode
        if mode == "static":
            self.settings.wallpaper.static_path = path
        elif mode == "live":
            self.settings.wallpaper.live_path = path

        save_settings(self.settings)

        # Snapshot for future Cancel
        self._saved_mode = mode
        self._saved_static_path = self.settings.wallpaper.static_path
        self._saved_live_path = self.settings.wallpaper.live_path
        self._saved_wallpaper_path = get_current_wallpaper()
        self._previewing = False

        logger.info("Wallpaper committed: mode=%s, path=%s", mode, path)
        return True

    def cancel(self) -> None:
        """Cancel action: revert to last-saved state."""
        if not self._previewing:
            return

        logger.info("Reverting wallpaper to last-saved state: mode=%s", self._saved_mode)

        # Stop live if running
        if self.live_ctrl.is_playing:
            self.live_ctrl.stop()

        # Restore previous state
        if self._saved_mode == "static" and self._saved_static_path:
            set_static_wallpaper(self._saved_static_path)
        elif self._saved_mode == "live" and self._saved_live_path:
            self.live_ctrl.start(
                video_path=self._saved_live_path,
                pause_on_battery=self.settings.wallpaper.pause_on_battery,
                pause_on_fullscreen=self.settings.wallpaper.pause_on_fullscreen,
            )
        elif self._saved_wallpaper_path:
            # Restore whatever wallpaper was set before
            set_static_wallpaper(self._saved_wallpaper_path)

        self._previewing = False
        self.mode_changed.emit(self._saved_mode)

    def stop_all(self) -> None:
        """Clean shutdown: stop live wallpaper, restore desktop."""
        if self.live_ctrl.is_playing:
            self.live_ctrl.stop()
            # Restore the previous static wallpaper if one was saved
            if self._saved_wallpaper_path:
                set_static_wallpaper(self._saved_wallpaper_path)
        logger.info("WallpaperManager stopped and cleaned up.")

    def restore_saved_mode(self) -> None:
        """On startup, restore the wallpaper mode from saved settings."""
        mode = self.settings.wallpaper.mode
        if mode == "static" and self.settings.wallpaper.static_path:
            set_static_wallpaper(self.settings.wallpaper.static_path)
            self.mode_changed.emit("static")
        elif mode == "live" and self.settings.wallpaper.live_path:
            self.live_ctrl.start(
                video_path=self.settings.wallpaper.live_path,
                pause_on_battery=self.settings.wallpaper.pause_on_battery,
                pause_on_fullscreen=self.settings.wallpaper.pause_on_fullscreen,
            )
            self.mode_changed.emit("live")
        else:
            self.mode_changed.emit("keep")
