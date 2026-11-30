"""In-process Taskbar Watchdog and Safety Thread.

Monitors explorer.exe restarts and system session changes (UAC prompts, lock screens).
If explorer restarts while the taskbar is supposed to be hidden, it ensures state consistency.
If a secure desktop (UAC / Lock Screen) is detected, it auto-restores the taskbar immediately.
"""

from __future__ import annotations
import ctypes
from PyQt6.QtCore import QThread, pyqtSignal
from neon_eternal.core.logger import get_logger
from neon_eternal.win32.taskbar import show_taskbar, hide_taskbar, is_taskbar_visible, ensure_default_desktop

logger = get_logger("NeonEternal.TaskbarWatchdog")


class TaskbarWatchdogThread(QThread):
    """Watches taskbar visibility and secure desktop events every 2 seconds."""

    taskbar_restored_by_safety = pyqtSignal(str)

    def __init__(self, interval_sec: float = 2.0, parent=None) -> None:
        super().__init__(parent)
        self.interval_sec = interval_sec
        self._running = True
        self._should_be_hidden = False
        self._on_secure_desktop = False

    def set_should_be_hidden(self, hidden: bool) -> None:
        """Update expected taskbar visibility state."""
        self._should_be_hidden = hidden

    def stop(self) -> None:
        """Signal thread to stop."""
        self._running = False
        self.wait(1500)

    def _is_secure_desktop_active(self) -> bool:
        """Check if UAC prompt, lock screen, or secure desktop is active."""
        try:
            user32 = ctypes.windll.user32
            # OpenInputDesktop returns NULL or fails if secure desktop (UAC/Winlogon) is active
            h_input = user32.OpenInputDesktop(0, False, 0x01FF)
            if not h_input:
                return True
            user32.CloseDesktop(h_input)
            return False
        except Exception:
            return False

    def run(self) -> None:
        logger.info("In-process Taskbar watchdog thread started.")
        while self._running:
            try:
                # 1. Check for Secure Desktop (UAC / Win+L Lock)
                secure_desktop = self._is_secure_desktop_active()
                if secure_desktop and not self._on_secure_desktop:
                    self._on_secure_desktop = True
                    logger.warning("Secure desktop / UAC detected. Auto-restoring taskbar for safety.")
                    show_taskbar()
                    self.taskbar_restored_by_safety.emit("UAC / Lock Screen detected")
                elif not secure_desktop and self._on_secure_desktop:
                    self._on_secure_desktop = False
                    logger.info("Returned from secure desktop.")
                    if self._should_be_hidden:
                        hide_taskbar()

                # 2. Check if Explorer restarted while taskbar was supposed to be hidden
                if self._should_be_hidden and not self._on_secure_desktop:
                    if is_taskbar_visible():
                        logger.info("Taskbar became visible while hide state active (Explorer restart?). Re-hiding.")
                        hide_taskbar()

            except Exception as e:
                logger.error("Error in taskbar watchdog loop: %s", e)

            # Sleep in small increments for responsive shutdown
            steps = int(self.interval_sec * 10)
            for _ in range(max(1, steps)):
                if not self._running:
                    break
                self.msleep(100)

        logger.info("In-process Taskbar watchdog thread stopped.")
