"""Windows Media & Now Playing Controller.

Dispatches standard media key events (Play/Pause, Next, Prev) via Win32 keybd_event
to control Spotify, YouTube, Apple Music, and system media players.
"""

from __future__ import annotations
import ctypes
from PyQt6.QtCore import QObject, pyqtSignal
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Media")

# Win32 Virtual Key Codes for Media
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_STOP = 0xB2
VK_MEDIA_PLAY_PAUSE = 0xB3
KEYEVENTF_KEYUP = 0x0002


def _send_virtual_key(vk_code: int) -> bool:
    """Send key down and key up events for a virtual key code."""
    try:
        user32 = ctypes.windll.user32
        # Key down
        user32.keybd_event(vk_code, 0, 0, 0)
        # Key up
        user32.keybd_event(vk_code, 0, KEYEVENTF_KEYUP, 0)
        return True
    except Exception as e:
        logger.error("Failed sending virtual key 0x%X: %s", vk_code, e)
        return False


class MediaController(QObject):
    """Controls system media playback."""

    playback_toggled = pyqtSignal()
    next_pressed = pyqtSignal()
    prev_pressed = pyqtSignal()

    def play_pause(self) -> bool:
        """Toggle system media Play/Pause."""
        success = _send_virtual_key(VK_MEDIA_PLAY_PAUSE)
        if success:
            logger.info("Sent VK_MEDIA_PLAY_PAUSE")
            self.playback_toggled.emit()
        return success

    def next_track(self) -> bool:
        """Skip to next media track."""
        success = _send_virtual_key(VK_MEDIA_NEXT_TRACK)
        if success:
            logger.info("Sent VK_MEDIA_NEXT_TRACK")
            self.next_pressed.emit()
        return success

    def previous_track(self) -> bool:
        """Go to previous media track."""
        success = _send_virtual_key(VK_MEDIA_PREV_TRACK)
        if success:
            logger.info("Sent VK_MEDIA_PREV_TRACK")
            self.prev_pressed.emit()
        return success
