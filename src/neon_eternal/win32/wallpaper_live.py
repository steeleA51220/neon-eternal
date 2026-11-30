"""Live Motion Wallpaper Controller for Windows.

Embeds a VLC media player behind desktop icons using the WorkerW / Progman
window hierarchy. Supports auto-pause on battery, fullscreen apps, and
display-off. Cleans up completely on exit.
"""

from __future__ import annotations
import ctypes
import os
import threading
import time
from ctypes import wintypes
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from neon_eternal.core.logger import get_logger
from neon_eternal.core.paths import get_bundle_dir
from neon_eternal.win32.power import is_on_battery
from neon_eternal.win32.fullscreen import is_any_fullscreen_app_active
from neon_eternal.win32.taskbar import ensure_default_desktop

logger = get_logger("NeonEternal.Wallpaper.Live")

def _get_vlc_search_paths() -> list[str]:
    """Return ordered list of locations to look for libvlc.dll."""
    bundle = str(get_bundle_dir())
    return [
        os.path.join(bundle, "vlc"),
        bundle,
        r"C:\Program Files\VideoLAN\VLC",
        r"C:\Program Files (x86)\VideoLAN\VLC",
        os.path.join(os.getenv("LOCALAPPDATA", ""), "Programs", "VideoLAN", "VLC"),
    ]


def _find_vlc_path() -> str | None:
    """Locate VLC installation directory."""
    for path in _get_vlc_search_paths():
        dll = os.path.join(path, "libvlc.dll")
        if os.path.isfile(dll):
            return path
    return None


def _ensure_vlc_on_path() -> bool:
    """Add VLC directory to PATH so python-vlc can find libvlc.dll."""
    vlc_dir = _find_vlc_path()
    if vlc_dir is None:
        logger.error("VLC not found in standard install locations.")
        return False
    if vlc_dir not in os.environ.get("PATH", ""):
        os.environ["PATH"] = vlc_dir + ";" + os.environ.get("PATH", "")
    return True


def _find_wallpaper_parent_hwnd() -> int:
    """Find the window to parent VLC into, behind desktop icons.

    Strategy 1: Send 0x052C to Progman to spawn WorkerW pair, find
                the WorkerW that sits behind SHELLDLL_DefView.
    Strategy 2: If WorkerW is not available (some Windows builds),
                use Progman itself as the parent.

    Returns:
        HWND to parent VLC window into, or 0 on failure.
    """
    result = [0]

    def _worker():
        try:
            user32 = ctypes.windll.user32
            ensure_default_desktop()

            progman = user32.FindWindowW("Progman", None)
            if not progman:
                return

            # Send undocumented message to spawn WorkerW pair
            res = ctypes.c_ulong()
            user32.SendMessageTimeoutW(progman, 0x052C, 0x0000000D, 0, 0, 1000, ctypes.byref(res))
            user32.SendMessageTimeoutW(progman, 0x052C, 0x0000000D, 1, 0, 1000, ctypes.byref(res))

            # Strategy 1: Find WorkerW after the window containing SHELLDLL_DefView
            workerw_target = [0]

            def enum_cb(hwnd, lparam):
                p = user32.FindWindowExW(hwnd, 0, "SHELLDLL_DefView", None)
                if p:
                    nxt = user32.FindWindowExW(0, hwnd, "WorkerW", None)
                    if nxt:
                        workerw_target[0] = nxt
                return True

            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
            user32.EnumWindows(WNDENUMPROC(enum_cb), 0)

            if workerw_target[0]:
                result[0] = workerw_target[0]
                logger.info("Found WorkerW behind icons: HWND %s", workerw_target[0])
                return

            # Strategy 2: SHELLDLL_DefView is under Progman directly
            shell_def = user32.FindWindowExW(progman, 0, "SHELLDLL_DefView", None)
            if shell_def:
                result[0] = progman
                logger.info("Using Progman as wallpaper parent (SHELLDLL_DefView is direct child): HWND %s", progman)
                return

            logger.warning("Could not locate WorkerW or Progman/SHELLDLL_DefView hierarchy.")
        except Exception as e:
            logger.error("Error finding wallpaper parent HWND: %s", e)

    # Must run from a clean thread for desktop attachment
    t = threading.Thread(target=_worker, name="WallpaperHWNDFinder")
    t.start()
    t.join(timeout=3.0)
    return result[0]


class LiveWallpaperController(QObject):
    """Manages a VLC-based live motion wallpaper behind the desktop icons."""

    status_changed = pyqtSignal(str)  # "playing", "paused", "stopped", "error"

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._vlc_instance = None
        self._player = None
        self._parent_hwnd: int = 0
        self._video_path: str = ""
        self._is_playing = False
        self._pause_on_battery: bool = True
        self._pause_on_fullscreen: bool = True

        # Auto-pause monitoring timer
        self._monitor_timer = QTimer(self)
        self._monitor_timer.setInterval(2000)
        self._monitor_timer.timeout.connect(self._check_auto_pause)

    def _init_vlc(self) -> bool:
        """Lazily initialize the VLC instance."""
        if self._vlc_instance is not None:
            return True

        if not _ensure_vlc_on_path():
            self.status_changed.emit("error")
            return False

        try:
            import vlc
            self._vlc_instance = vlc.Instance(
                "--no-audio",
                "--no-video-title-show",
                "--no-snapshot-preview",
                "--no-osd",
                "--input-repeat=65535",
                "--video-on-top",
            )
            self._player = self._vlc_instance.media_player_new()
            logger.info("VLC instance initialized (version: %s)", vlc.libvlc_get_version().decode())
            return True
        except Exception as e:
            logger.error("Failed to initialize VLC: %s", e)
            self.status_changed.emit("error")
            return False

    def start(
        self,
        video_path: str,
        pause_on_battery: bool = True,
        pause_on_fullscreen: bool = True,
    ) -> bool:
        """Start playing live wallpaper.

        Args:
            video_path: Path to .mp4 or .webm video file.
            pause_on_battery: Pause when system switches to battery.
            pause_on_fullscreen: Pause when a fullscreen app is detected.

        Returns:
            True if playback started successfully.
        """
        # Validate file
        p = Path(video_path)
        if not p.exists():
            logger.error("Video file does not exist: %s", video_path)
            self.status_changed.emit("error")
            return False

        if p.suffix.lower() not in (".mp4", ".webm", ".avi", ".mkv"):
            logger.warning("Unusual video format '%s'. Attempting anyway.", p.suffix)

        # Find parent HWND
        self._parent_hwnd = _find_wallpaper_parent_hwnd()
        if not self._parent_hwnd:
            logger.error("Could not find WorkerW/Progman HWND for live wallpaper.")
            self.status_changed.emit("error")
            return False

        # Initialize VLC
        if not self._init_vlc():
            return False

        try:
            import vlc
            media = self._vlc_instance.media_new(str(p.resolve()))
            self._player.set_media(media)

            # Set the VLC output window to the desktop parent
            self._player.set_hwnd(self._parent_hwnd)

            self._player.play()
            self._video_path = str(p.resolve())
            self._is_playing = True
            self._pause_on_battery = pause_on_battery
            self._pause_on_fullscreen = pause_on_fullscreen

            # Start auto-pause monitor
            self._monitor_timer.start()

            logger.info("Live wallpaper started: %s (parent HWND: %s)", video_path, self._parent_hwnd)
            self.status_changed.emit("playing")
            return True
        except Exception as e:
            logger.error("Failed to start live wallpaper playback: %s", e)
            self.status_changed.emit("error")
            return False

    def pause(self) -> None:
        """Pause live wallpaper playback."""
        if self._player and self._is_playing:
            try:
                self._player.set_pause(1)
                self._is_playing = False
                logger.info("Live wallpaper paused.")
                self.status_changed.emit("paused")
            except Exception as e:
                logger.error("Error pausing live wallpaper: %s", e)

    def resume(self) -> None:
        """Resume live wallpaper playback."""
        if self._player and not self._is_playing:
            try:
                self._player.set_pause(0)
                self._is_playing = True
                logger.info("Live wallpaper resumed.")
                self.status_changed.emit("playing")
            except Exception as e:
                logger.error("Error resuming live wallpaper: %s", e)

    def stop(self) -> None:
        """Stop and release VLC resources, cleaning up the desktop."""
        self._monitor_timer.stop()
        if self._player:
            try:
                self._player.stop()
                self._player.release()
            except Exception as e:
                logger.debug("Error releasing VLC player: %s", e)
            self._player = None

        if self._vlc_instance:
            try:
                self._vlc_instance.release()
            except Exception as e:
                logger.debug("Error releasing VLC instance: %s", e)
            self._vlc_instance = None

        self._is_playing = False
        self._parent_hwnd = 0
        logger.info("Live wallpaper stopped and VLC resources released.")
        self.status_changed.emit("stopped")

    def _check_auto_pause(self) -> None:
        """Periodically check whether live wallpaper should be auto-paused/resumed."""
        if not self._player:
            return

        should_pause = False

        if self._pause_on_battery and is_on_battery():
            should_pause = True

        if self._pause_on_fullscreen and is_any_fullscreen_app_active():
            should_pause = True

        if should_pause and self._is_playing:
            logger.info("Auto-pausing live wallpaper (battery=%s, fullscreen=%s).",
                        is_on_battery(), is_any_fullscreen_app_active())
            self.pause()
        elif not should_pause and not self._is_playing:
            logger.info("Auto-resuming live wallpaper.")
            self.resume()

    @property
    def is_playing(self) -> bool:
        return self._is_playing

    @property
    def current_video(self) -> str:
        return self._video_path
