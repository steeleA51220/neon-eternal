"""Audio Controller using pycaw for master volume and mute state."""

from __future__ import annotations
import threading
from typing import Optional
from PyQt6.QtCore import QObject, pyqtSignal
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Audio")


class AudioController(QObject):
    """Manages system master volume and mute toggles via Windows Core Audio (pycaw)."""

    volume_changed = pyqtSignal(float)  # 0.0 to 1.0
    mute_changed = pyqtSignal(bool)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._endpoint_volume = None
        self._init_endpoint()

    def _init_endpoint(self) -> bool:
        """Initialize or re-acquire the master volume COM endpoint."""
        try:
            from pycaw.pycaw import AudioUtilities
            speakers = AudioUtilities.GetSpeakers()
            if speakers is None:
                logger.warning("No default audio output endpoint found.")
                return False

            # Support both pycaw legacy and modern AudioDevice wrapper
            if hasattr(speakers, "EndpointVolume"):
                self._endpoint_volume = speakers.EndpointVolume
            elif hasattr(speakers, "Activate"):
                from pycaw.pycaw import IAudioEndpointVolume
                from comtypes import CLSCTX_ALL
                import ctypes
                interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                self._endpoint_volume = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))

            return self._endpoint_volume is not None
        except Exception as e:
            logger.error("Failed to initialize Core Audio endpoint: %s", e)
            return False

    def get_volume(self) -> float:
        """Return master volume level as float between 0.0 and 1.0."""
        try:
            if self._endpoint_volume or self._init_endpoint():
                vol = float(self._endpoint_volume.GetMasterVolumeLevelScalar())
                return max(0.0, min(1.0, vol))
        except Exception as e:
            logger.debug("Error querying master volume: %s", e)
            # Try re-initializing once
            self._init_endpoint()
        return 0.5

    def set_volume(self, level: float) -> bool:
        """Set master volume level (0.0 to 1.0)."""
        clamped = max(0.0, min(1.0, float(level)))
        try:
            if self._endpoint_volume or self._init_endpoint():
                self._endpoint_volume.SetMasterVolumeLevelScalar(clamped, None)
                self.volume_changed.emit(clamped)
                return True
        except Exception as e:
            logger.error("Error setting master volume to %s: %s", clamped, e)
        return False

    def is_muted(self) -> bool:
        """Return True if audio is muted."""
        try:
            if self._endpoint_volume or self._init_endpoint():
                return bool(self._endpoint_volume.GetMute())
        except Exception as e:
            logger.debug("Error querying mute state: %s", e)
        return False

    def set_muted(self, muted: bool) -> bool:
        """Set mute state."""
        try:
            if self._endpoint_volume or self._init_endpoint():
                self._endpoint_volume.SetMute(int(muted), None)
                self.mute_changed.emit(muted)
                return True
        except Exception as e:
            logger.error("Error setting mute state: %s", e)
        return False

    def toggle_mute(self) -> bool:
        """Toggle mute state and return new state."""
        new_state = not self.is_muted()
        self.set_muted(new_state)
        return new_state
