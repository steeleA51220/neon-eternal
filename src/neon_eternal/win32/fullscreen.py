"""Fullscreen application detection for Windows.

Determines if a game, video player, or presentation is currently running in
fullscreen mode to allow auto-hiding the Dynamic Island or pausing live wallpapers.
"""

from __future__ import annotations
import ctypes
from ctypes import wintypes
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Fullscreen")

# Win32 Structures
class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]

# Common desktop and shell window classes that should never trigger fullscreen hide
IGNORED_WINDOW_CLASSES = {
    "Progman",
    "WorkerW",
    "Shell_TrayWnd",
    "Shell_SecondaryTrayWnd",
    "Windows.UI.Core.CoreWindow",
}


def is_any_fullscreen_app_active(excluded_hwnds: set[int] | None = None) -> bool:
    """Check if the currently active foreground window is fullscreen.

    Args:
        excluded_hwnds: Set of HWNDs belonging to this application to ignore.

    Returns:
        True if an active fullscreen window is detected, False otherwise.
    """
    if excluded_hwnds is None:
        excluded_hwnds = set()

    try:
        user32 = ctypes.windll.user32

        fg_hwnd = user32.GetForegroundWindow()
        if not fg_hwnd or fg_hwnd in excluded_hwnds:
            return False

        # Check window class name
        class_buffer = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(fg_hwnd, class_buffer, 256)
        class_name = class_buffer.value
        if class_name in IGNORED_WINDOW_CLASSES:
            return False

        # Check if window is minimized or not visible
        if user32.IsIconic(fg_hwnd) or not user32.IsWindowVisible(fg_hwnd):
            return False

        # Get foreground window rectangle
        win_rect = RECT()
        if not user32.GetWindowRect(fg_hwnd, ctypes.byref(win_rect)):
            return False

        # Get monitor for this window (MONITOR_DEFAULTTONEAREST = 2)
        h_monitor = user32.MonitorFromWindow(fg_hwnd, 2)
        if not h_monitor:
            return False

        # MONITORINFO structure
        class MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", RECT),
                ("rcWork", RECT),
                ("dwFlags", wintypes.DWORD),
            ]

        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if not user32.GetMonitorInfoW(h_monitor, ctypes.byref(mi)):
            return False

        mon_rect = mi.rcMonitor

        # Window is fullscreen if its bounds match or exceed the monitor rect
        is_fullscreen = (
            win_rect.left <= mon_rect.left
            and win_rect.top <= mon_rect.top
            and win_rect.right >= mon_rect.right
            and win_rect.bottom >= mon_rect.bottom
        )

        return bool(is_fullscreen)
    except Exception as e:
        logger.debug("Error checking fullscreen application: %s", e)
        return False
