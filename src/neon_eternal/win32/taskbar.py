"""Windows Taskbar Controller with Multi-Monitor support and fail-safe recovery.

Controls Shell_TrayWnd and Shell_SecondaryTrayWnd visibility using Win32 APIs.
Every call is wrapped with try/except and logs verified visibility status.
Includes automatic desktop attachment to operate reliably across sessions and sandboxes.
"""

from __future__ import annotations
import atexit
import ctypes
import threading
from ctypes import wintypes
from typing import List
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Taskbar")

SW_HIDE = 0
SW_SHOW = 5
SW_SHOWNA = 8

# Window redraw flags
RDW_INVALIDATE = 0x0001
RDW_ERASE = 0x0004
RDW_ALLCHILDREN = 0x0080
RDW_FRAME = 0x0400

_CACHED_HWNDS: List[int] = []


def ensure_default_desktop() -> bool:
    """Ensure current thread is attached to interactive user desktop."""
    try:
        user32 = ctypes.windll.user32
        h_default = user32.OpenDesktopW("default", 0, False, 0x01FF)
        if h_default:
            res = user32.SetThreadDesktop(h_default)
            return bool(res)
    except Exception as e:
        logger.debug("Failed attaching to default desktop: %s", e)
    return False


def _query_hwnds_raw() -> List[int]:
    """Enumerate taskbar windows directly in the calling thread."""
    user32 = ctypes.windll.user32
    hwnds: List[int] = []
    try:
        primary_hwnd = user32.FindWindowW("Shell_TrayWnd", None)
        if primary_hwnd:
            hwnds.append(primary_hwnd)

        curr = 0
        while True:
            curr = user32.FindWindowExW(0, curr, "Shell_SecondaryTrayWnd", None)
            if not curr:
                break
            hwnds.append(curr)
    except Exception as e:
        logger.debug("Error in _query_hwnds_raw: %s", e)
    return hwnds


def get_all_taskbar_hwnds() -> List[int]:
    """Retrieve HWNDs for primary Shell_TrayWnd and all Shell_SecondaryTrayWnd.

    If current thread cannot locate taskbar (e.g. running on secondary virtual desktop),
    attaches a clean worker thread to Default desktop to resolve HWNDs.
    """
    global _CACHED_HWNDS

    # Try current thread first
    ensure_default_desktop()
    hwnds = _query_hwnds_raw()
    if hwnds:
        _CACHED_HWNDS = hwnds
        return hwnds

    # If already cached and valid, reuse
    if _CACHED_HWNDS:
        user32 = ctypes.windll.user32
        if any(user32.IsWindow(h) for h in _CACHED_HWNDS):
            return _CACHED_HWNDS

    # Query in clean desktop worker thread
    thread_result: List[int] = []

    def _worker():
        ensure_default_desktop()
        found = _query_hwnds_raw()
        thread_result.extend(found)

    t = threading.Thread(target=_worker, name="TaskbarDesktopResolver")
    t.start()
    t.join(timeout=1.0)

    if thread_result:
        _CACHED_HWNDS = thread_result
        return thread_result

    return _CACHED_HWNDS


def is_taskbar_visible() -> bool:
    """Check if the primary Windows taskbar is currently visible."""
    hwnds = get_all_taskbar_hwnds()
    if not hwnds:
        return True

    user32 = ctypes.windll.user32
    try:
        primary = hwnds[0]
        if user32.IsWindow(primary):
            return bool(user32.IsWindowVisible(primary))
    except Exception as e:
        logger.error("Error checking taskbar visibility: %s", e)
    return True


def show_taskbar() -> bool:
    """Restore all Windows taskbars to visible state and trigger redraw."""
    hwnds = get_all_taskbar_hwnds()
    if not hwnds:
        logger.warning("No taskbar windows found to restore.")
        return False

    user32 = ctypes.windll.user32
    success = True
    for hwnd in hwnds:
        try:
            user32.ShowWindow(hwnd, SW_SHOW)
            user32.RedrawWindow(
                hwnd,
                None,
                None,
                RDW_INVALIDATE | RDW_ERASE | RDW_ALLCHILDREN | RDW_FRAME,
            )
            is_vis = bool(user32.IsWindowVisible(hwnd))
            if not is_vis:
                user32.ShowWindow(hwnd, SW_SHOWNA)
                is_vis = bool(user32.IsWindowVisible(hwnd))
            logger.info("Restored taskbar HWND %s (IsVisible=%s)", hwnd, is_vis)
            if not is_vis:
                success = False
        except Exception as e:
            logger.error("Failed restoring taskbar HWND %s: %s", hwnd, e)
            success = False

    return success


def hide_taskbar() -> bool:
    """Hide all Windows taskbars."""
    hwnds = get_all_taskbar_hwnds()
    if not hwnds:
        logger.warning("No taskbar windows found to hide.")
        return False

    user32 = ctypes.windll.user32
    success = True
    for hwnd in hwnds:
        try:
            user32.ShowWindow(hwnd, SW_HIDE)
            is_vis = bool(user32.IsWindowVisible(hwnd))
            logger.info("Hidden taskbar HWND %s (IsVisible=%s)", hwnd, is_vis)
            if is_vis:
                success = False
        except Exception as e:
            logger.error("Failed hiding taskbar HWND %s: %s", hwnd, e)
            success = False

    return success


@atexit.register
def _emergency_taskbar_restore() -> None:
    try:
        show_taskbar()
    except Exception:
        pass
