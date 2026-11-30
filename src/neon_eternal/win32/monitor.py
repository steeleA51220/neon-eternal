"""Monitor detection, DPI scaling, and screen geometry resolution.

Computes exact top-center positioning coordinates for the Dynamic Island
across single or multi-monitor Windows setups.
"""

from __future__ import annotations
import ctypes
from typing import Tuple
from PyQt6.QtCore import QRect
from PyQt6.QtGui import QGuiApplication, QScreen
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Monitor")

SM_CXSCREEN = 0
SM_CYSCREEN = 1


class MonitorManager:
    """Manages monitor geometries and top-center anchor positions."""

    @staticmethod
    def get_screen(monitor_index: int = 0) -> QScreen | None:
        """Get the specified screen, falling back to primary screen."""
        try:
            screens = QGuiApplication.screens()
            if 0 <= monitor_index < len(screens):
                return screens[monitor_index]
            primary = QGuiApplication.primaryScreen()
            if primary is not None:
                return primary
            if len(screens) > 0:
                return screens[0]
        except Exception as e:
            logger.debug("Failed querying QGuiApplication.screens(): %s", e)
        return None

    @classmethod
    def get_screen_geometry(cls, monitor_index: int = 0) -> QRect:
        """Return the available geometry for the specified screen with Win32 fallback."""
        screen = cls.get_screen(monitor_index)
        if screen is not None:
            return screen.geometry()

        # Fallback to Win32 GetSystemMetrics if Qt screens are not yet ready
        try:
            user32 = ctypes.windll.user32
            width = user32.GetSystemMetrics(SM_CXSCREEN)
            height = user32.GetSystemMetrics(SM_CYSCREEN)
            if width > 0 and height > 0:
                return QRect(0, 0, width, height)
        except Exception as e:
            logger.warning("Win32 fallback for screen metrics failed: %s", e)

        return QRect(0, 0, 1920, 1080)

    @classmethod
    def calculate_top_center_rect(
        cls,
        width: int,
        height: int,
        top_offset: int = 8,
        monitor_index: int = 0,
    ) -> QRect:
        """Calculate top-center anchored QRect on the target monitor.

        Args:
            width: Width of the pill/island.
            height: Height of the pill/island.
            top_offset: Vertical margin from the top edge of the screen.
            monitor_index: Monitor index (0 = primary).

        Returns:
            QRect positioned at top-center.
        """
        geom = cls.get_screen_geometry(monitor_index)
        x = geom.x() + (geom.width() - width) // 2
        y = geom.y() + top_offset
        return QRect(x, y, width, height)
