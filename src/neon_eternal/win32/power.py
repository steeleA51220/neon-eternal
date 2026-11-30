"""Battery and power state detection for Windows.

Queries the Win32 SYSTEM_POWER_STATUS struct to determine AC/battery state,
used to auto-pause live wallpapers and reduce resource consumption on battery.
"""

from __future__ import annotations
import ctypes
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Power")


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_byte),
        ("BatteryFlag", ctypes.c_byte),
        ("BatteryLifePercent", ctypes.c_byte),
        ("SystemStatusFlag", ctypes.c_byte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    ]


def is_on_battery() -> bool:
    """Return True if system is currently running on battery power."""
    try:
        sps = SYSTEM_POWER_STATUS()
        if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(sps)):
            # ACLineStatus: 0 = Offline (battery), 1 = Online (AC), 255 = Unknown
            return sps.ACLineStatus == 0
    except Exception as e:
        logger.debug("Failed to query power status: %s", e)
    return False


def get_battery_percent() -> int:
    """Return current battery percentage (0-100), or -1 if unavailable."""
    try:
        sps = SYSTEM_POWER_STATUS()
        if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(sps)):
            pct = sps.BatteryLifePercent
            if 0 <= pct <= 100:
                return pct
    except Exception as e:
        logger.debug("Failed to query battery percentage: %s", e)
    return -1
