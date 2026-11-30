"""Win32 Acrylic Glassmorphism Blur Effect.

Applies real Windows Acrylic blur-behind to Qt frameless windows using
Win32 undocumented SetWindowCompositionAttribute API with fallbacks to DWM APIs.
"""

from __future__ import annotations
import ctypes
from ctypes import wintypes
from typing import Tuple
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Acrylic")

# Win32 Constants
WCA_ACCENT_POLICY = 19

# Accent States
ACCENT_DISABLED = 0
ACCENT_ENABLE_GRADIENT = 1
ACCENT_ENABLE_TRANSPARENTGRADIENT = 2
ACCENT_ENABLE_BLURBEHIND = 3
ACCENT_ENABLE_ACRYLICBLURBEHIND = 4
ACCENT_ENABLE_HOSTBACKDROP = 5


class ACCENT_POLICY(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_uint),
        ("AnimationId", ctypes.c_int),
    ]


class WINCOMPATTRDATA(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.c_void_p),
        ("SizeOfData", ctypes.c_size_t),
    ]


def _pack_abgr_color(r: int, g: int, b: int, a: int) -> int:
    """Pack RGBA into Windows ABGR integer format."""
    return ((a & 0xFF) << 24) | ((b & 0xFF) << 16) | ((g & 0xFF) << 8) | (r & 0xFF)


def apply_acrylic_effect(
    hwnd: int,
    tint_color: Tuple[int, int, int] = (15, 17, 26),
    alpha: int = 190,
) -> bool:
    """Apply native Acrylic blur behind to the specified window handle (HWND).

    Args:
        hwnd: Integer HWND of the Qt window.
        tint_color: (R, G, B) tuple for the dark glass background tint.
        alpha: 0 (completely transparent) to 255 (opaque).

    Returns:
        True if acrylic effect was applied successfully, False otherwise.
    """
    if not hwnd:
        logger.warning("Invalid HWND provided to apply_acrylic_effect.")
        return False

    try:
        user32 = ctypes.windll.user32
        if not hasattr(user32, "SetWindowCompositionAttribute"):
            logger.debug("SetWindowCompositionAttribute not exported by user32.")
            return False

        r, g, b = tint_color
        gradient_color = _pack_abgr_color(r, g, b, alpha)

        accent = ACCENT_POLICY()
        accent.AccentState = ACCENT_ENABLE_ACRYLICBLURBEHIND
        accent.AccentFlags = 2  # Draw window borders / luminence flags
        accent.GradientColor = gradient_color
        accent.AnimationId = 0

        data = WINCOMPATTRDATA()
        data.Attribute = WCA_ACCENT_POLICY
        data.Data = ctypes.cast(ctypes.pointer(accent), ctypes.c_void_p)
        data.SizeOfData = ctypes.sizeof(accent)

        # SetWindowCompositionAttribute returns BOOL
        result = user32.SetWindowCompositionAttribute(
            wintypes.HWND(hwnd),
            ctypes.byref(data),
        )

        if result:
            logger.debug("Successfully applied Acrylic blur-behind to HWND %s", hwnd)
            return True
        else:
            logger.debug("SetWindowCompositionAttribute returned 0 for HWND %s", hwnd)
            return False
    except Exception as e:
        logger.warning("Error applying Acrylic effect on HWND %s: %s", hwnd, e)
        return False
