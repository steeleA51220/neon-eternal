"""Global Win32 Hotkey Manager using RegisterHotKey and Qt Native Event Filter.

Captures system-wide hotkeys (default: Ctrl+Alt+T) without relying on
unreliable polling or external hook libraries.
"""

from __future__ import annotations
import ctypes
from ctypes import wintypes
from typing import Callable, Dict
from PyQt6.QtCore import QAbstractNativeEventFilter, QCoreApplication, QObject, pyqtSignal
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Hotkey")

# Win32 Hotkey modifiers
MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000

WM_HOTKEY = 0x0312


class _Win32NativeEventFilter(QAbstractNativeEventFilter):
    """Intercepts Windows WM_HOTKEY messages dispatched to the application."""

    def __init__(self, dispatcher: Callable[[int], None]) -> None:
        super().__init__()
        self.dispatcher = dispatcher

    def nativeEventFilter(self, event_type, message):
        if event_type == b"windows_generic_MSG":
            try:
                # Cast message pointer to Win32 MSG struct
                msg = ctypes.wintypes.MSG.from_address(int(message))
                if msg.message == WM_HOTKEY:
                    hotkey_id = int(msg.wParam)
                    self.dispatcher(hotkey_id)
                    return True, 0
            except Exception as e:
                logger.debug("Error processing nativeEventFilter: %s", e)
        return False, 0


class GlobalHotkeyManager(QObject):
    """Registers and handles global Win32 hotkeys."""

    hotkey_triggered = pyqtSignal(int)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._callbacks: Dict[int, Callable[[], None]] = {}
        self._registered_ids: set[int] = set()
        self._filter = _Win32NativeEventFilter(self._on_hotkey_dispatched)
        self._installed = False

    def _ensure_filter_installed(self) -> None:
        if not self._installed:
            app = QCoreApplication.instance()
            if app:
                app.installNativeEventFilter(self._filter)
                self._installed = True

    def _on_hotkey_dispatched(self, hotkey_id: int) -> None:
        logger.info("Global hotkey triggered (ID: %s)", hotkey_id)
        self.hotkey_triggered.emit(hotkey_id)
        callback = self._callbacks.get(hotkey_id)
        if callback:
            try:
                callback()
            except Exception as e:
                logger.error("Error executing hotkey callback: %s", e)

    def register_hotkey(
        self,
        hotkey_id: int,
        modifiers: int,
        vk_code: int,
        callback: Callable[[], None] | None = None,
    ) -> bool:
        """Register a global system-wide hotkey.

        Args:
            hotkey_id: Unique integer identifier.
            modifiers: Combination of MOD_CONTROL, MOD_ALT, MOD_SHIFT, MOD_WIN.
            vk_code: Virtual key code (e.g. ord('T')).
            callback: Function to invoke when hotkey is pressed.

        Returns:
            True if registration succeeded, False otherwise.
        """
        self._ensure_filter_installed()

        try:
            user32 = ctypes.windll.user32
            # Add MOD_NOREPEAT to prevent spamming on hold
            mod_flags = modifiers | MOD_NOREPEAT
            res = user32.RegisterHotKey(None, hotkey_id, mod_flags, vk_code)
            if res:
                self._registered_ids.add(hotkey_id)
                if callback:
                    self._callbacks[hotkey_id] = callback
                logger.info(
                    "Registered global hotkey (ID: %s, Mod: 0x%X, VK: 0x%X)",
                    hotkey_id,
                    modifiers,
                    vk_code,
                )
                return True
            else:
                last_err = ctypes.GetLastError()
                logger.warning(
                    "Failed to register global hotkey (ID: %s, Win32 Error: %s)",
                    hotkey_id,
                    last_err,
                )
                return False
        except Exception as e:
            logger.error("Exception registering hotkey %s: %s", hotkey_id, e)
            return False

    def unregister_hotkey(self, hotkey_id: int) -> bool:
        """Unregister a previously registered hotkey."""
        try:
            user32 = ctypes.windll.user32
            res = user32.UnregisterHotKey(None, hotkey_id)
            if hotkey_id in self._registered_ids:
                self._registered_ids.remove(hotkey_id)
            self._callbacks.pop(hotkey_id, None)
            return bool(res)
        except Exception as e:
            logger.error("Exception unregistering hotkey %s: %s", hotkey_id, e)
            return False

    def unregister_all(self) -> None:
        """Unregister all active hotkeys."""
        for hid in list(self._registered_ids):
            self.unregister_hotkey(hid)
        if self._installed:
            app = QCoreApplication.instance()
            if app:
                app.removeNativeEventFilter(self._filter)
            self._installed = False
        logger.info("All global hotkeys unregistered.")
