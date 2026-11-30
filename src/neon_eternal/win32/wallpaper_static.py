"""Static Wallpaper Controller for Windows.

Sets desktop wallpaper using SystemParametersInfoW(SPI_SETDESKWALLPAPER)
with SPIF_UPDATEINIFILE | SPIF_SENDCHANGE for immediate registry update.
"""

from __future__ import annotations
import ctypes
from pathlib import Path
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Wallpaper.Static")

SPI_SETDESKWALLPAPER = 0x0014
SPI_GETDESKWALLPAPER = 0x0073
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02

MAX_PATH = 260


def get_current_wallpaper() -> str:
    """Return the file path of the current desktop wallpaper."""
    try:
        buf = ctypes.create_unicode_buffer(MAX_PATH)
        ctypes.windll.user32.SystemParametersInfoW(
            SPI_GETDESKWALLPAPER, MAX_PATH, buf, 0
        )
        return buf.value
    except Exception as e:
        logger.error("Failed to get current wallpaper: %s", e)
        return ""


def set_static_wallpaper(image_path: str) -> bool:
    """Set a static image as the desktop wallpaper.

    Args:
        image_path: Absolute path to .jpg, .png, .bmp, or .webp image.

    Returns:
        True if wallpaper was set successfully.
    """
    p = Path(image_path)
    if not p.exists():
        logger.error("Wallpaper image does not exist: %s", image_path)
        return False

    suffix = p.suffix.lower()
    if suffix not in (".jpg", ".jpeg", ".png", ".bmp", ".webp"):
        logger.warning("Unsupported wallpaper format '%s'. Attempting anyway.", suffix)

    try:
        abs_path = str(p.resolve())
        result = ctypes.windll.user32.SystemParametersInfoW(
            SPI_SETDESKWALLPAPER,
            0,
            abs_path,
            SPIF_UPDATEINIFILE | SPIF_SENDCHANGE,
        )
        if result:
            logger.info("Static wallpaper set successfully: %s", abs_path)
            return True
        else:
            logger.error("SystemParametersInfoW returned 0 for wallpaper: %s", abs_path)
            return False
    except Exception as e:
        logger.error("Error setting static wallpaper: %s", e)
        return False
