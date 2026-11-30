"""DPI awareness initialization for Windows.

Enforces Per-Monitor V2 DPI awareness to prevent fuzzy scaling on multi-monitor
setups and modern high-DPI displays. Fully wrapped in try/except with fallbacks.
"""

from __future__ import annotations
import ctypes
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.DPI")

# DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
# PROCESS_PER_MONITOR_DPI_AWARE = 2


def init_dpi_awareness() -> bool:
    """Set process DPI awareness using the highest supported Win32 API.

    Returns:
        True if any DPI awareness mode succeeded, False otherwise.
    """
    # 1. Try SetProcessDpiAwarenessContext (Windows 10 1703+)
    try:
        user32 = ctypes.windll.user32
        if hasattr(user32, "SetProcessDpiAwarenessContext"):
            # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 is ((DPI_AWARENESS_CONTEXT)-4)
            result = user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
            if result:
                logger.info("Successfully set Per-Monitor V2 DPI Awareness Context.")
                return True
    except Exception as e:
        logger.debug("SetProcessDpiAwarenessContext failed or unsupported: %s", e)

    # 2. Fall back to SetProcessDpiAwareness (Windows 8.1 / Windows 10)
    try:
        shcore = ctypes.windll.shcore
        if hasattr(shcore, "SetProcessDpiAwareness"):
            # 2 = PROCESS_PER_MONITOR_DPI_AWARE
            hr = shcore.SetProcessDpiAwareness(2)
            if hr == 0:  # S_OK
                logger.info("Successfully set Per-Monitor DPI Awareness via shcore.")
                return True
    except Exception as e:
        logger.debug("SetProcessDpiAwareness failed or unsupported: %s", e)

    # 3. Fall back to SetProcessDPIAware (Windows Vista / 7)
    try:
        user32 = ctypes.windll.user32
        if hasattr(user32, "SetProcessDPIAware"):
            res = user32.SetProcessDPIAware()
            if res:
                logger.info("Set basic System DPI Awareness via user32.SetProcessDPIAware.")
                return True
    except Exception as e:
        logger.warning("All Win32 DPI awareness calls failed: %s", e)

    return False
