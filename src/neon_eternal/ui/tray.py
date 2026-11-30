"""System Tray controller for Neon Eternal.

Provides persistent access from the Windows taskbar notification area,
including emergency taskbar restoration and status indication.
"""

from __future__ import annotations
from typing import Callable
from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont, QPen
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QApplication
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Tray")


def create_default_tray_pixmap(size: int = 64, taskbar_hidden: bool = False) -> QPixmap:
    """Generate a high-DPI neon tray icon programmatically (no missing asset risk)."""
    pixmap = QPixmap(size, size)
    pixmap.fill(QColor(0, 0, 0, 0))  # Transparent background

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Outer neon glow circle (Cyan / Magenta)
    pen = QPen(QColor(0, 240, 255), size * 0.08)
    painter.setPen(pen)
    painter.drawEllipse(int(size * 0.1), int(size * 0.1), int(size * 0.8), int(size * 0.8))

    # Inner dark fill
    painter.setBrush(QColor(15, 17, 26, 230))
    painter.setPen(QColor(0, 0, 0, 0))
    painter.drawEllipse(int(size * 0.15), int(size * 0.15), int(size * 0.7), int(size * 0.7))

    # "NE" Monogram text
    painter.setPen(QColor(255, 255, 255))
    font = QFont("Segoe UI", int(size * 0.32), QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), 0x0084, "NE")  # Qt.AlignmentFlag.AlignCenter

    # If taskbar is hidden, draw warning red dot in bottom-right
    if taskbar_hidden:
        painter.setBrush(QColor(255, 50, 50))
        painter.setPen(QPen(QColor(255, 255, 255), 1.5))
        dot_r = int(size * 0.18)
        painter.drawEllipse(int(size * 0.7), int(size * 0.7), dot_r, dot_r)

    painter.end()
    return pixmap


class SystemTrayController(QObject):
    """Manages the Windows System Tray icon, menu, and notifications."""

    restore_taskbar_requested = pyqtSignal()
    toggle_notch_requested = pyqtSignal()
    open_settings_requested = pyqtSignal()
    pause_live_wallpaper_requested = pyqtSignal()
    exit_requested = pyqtSignal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.tray_icon = QSystemTrayIcon(self)
        self._init_ui()

    def _init_ui(self) -> None:
        self.update_icon(taskbar_hidden=False)
        self.tray_icon.setToolTip("Neon Eternal")

        menu = QMenu()
        menu.setStyleSheet("""
            QMenu {
                background-color: #12141F;
                color: #FFFFFF;
                border: 1px solid #00F0FF;
                border-radius: 8px;
                padding: 6px;
                font-family: 'Segoe UI';
                font-size: 13px;
            }
            QMenu::item {
                padding: 6px 24px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #1E2337;
                color: #00F0FF;
            }
            QMenu::separator {
                height: 1px;
                background: #2D334D;
                margin: 4px 8px;
            }
        """)

        # Title Item
        title_action = menu.addAction("Neon Eternal v1.0")
        title_action.setEnabled(False)

        menu.addSeparator()

        # Quick Actions
        self.action_restore_taskbar = menu.addAction("🛡️ Restore Taskbar")
        self.action_restore_taskbar.triggered.connect(self.restore_taskbar_requested.emit)

        self.action_toggle_notch = menu.addAction("🌌 Toggle Notch Overlay")
        self.action_toggle_notch.triggered.connect(self.toggle_notch_requested.emit)

        self.action_settings = menu.addAction("⚙️ Open Settings")
        self.action_settings.triggered.connect(self.open_settings_requested.emit)

        self.action_pause_wallpaper = menu.addAction("⏸️ Pause Live Wallpaper")
        self.action_pause_wallpaper.triggered.connect(self.pause_live_wallpaper_requested.emit)

        menu.addSeparator()

        # Exit
        self.action_exit = menu.addAction("❌ Exit Neon Eternal")
        self.action_exit.triggered.connect(self.exit_requested.emit)

        self.tray_icon.setContextMenu(menu)
        self.tray_icon.activated.connect(self._on_tray_activated)

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            logger.info("Tray double-clicked; opening settings.")
            self.open_settings_requested.emit()

    def update_icon(self, taskbar_hidden: bool = False) -> None:
        """Update the tray icon to reflect system status."""
        pixmap = create_default_tray_pixmap(64, taskbar_hidden=taskbar_hidden)
        self.tray_icon.setIcon(QIcon(pixmap))

    def show(self) -> None:
        """Display the tray icon."""
        self.tray_icon.show()
        logger.info("System tray icon displayed.")

    def show_message(self, title: str, message: str, msecs: int = 3000) -> None:
        """Display a native Windows balloon / toast notification."""
        if self.tray_icon.isVisible():
            self.tray_icon.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, msecs)
