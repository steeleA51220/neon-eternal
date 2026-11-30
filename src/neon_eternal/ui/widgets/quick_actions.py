"""Windows Quick Actions Toolbar (Wi-Fi, Bluetooth, Night Light, Battery)."""

from __future__ import annotations
import os
import subprocess
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QPushButton
from neon_eternal.win32.power import is_on_battery, get_battery_percent
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.QuickActions")


class QuickActionsWidget(QWidget):
    """Row of quick action toggles for Windows system settings."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._init_ui()

        # Update battery periodic timer
        self._timer = QTimer(self)
        self._timer.setInterval(5000)
        self._timer.timeout.connect(self._update_battery)
        self._timer.start()

    def _init_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        btn_style = """
            QPushButton {
                background: #151824;
                color: #DDE2F0;
                border: 1px solid #262D42;
                border-radius: 8px;
                padding: 6px 10px;
                font-family: 'Segoe UI';
                font-size: 11px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: #1E2336;
                border-color: #00F0FF;
                color: #00F0FF;
            }
        """

        # 1. Wi-Fi
        self.btn_wifi = QPushButton("📶 Wi-Fi", self)
        self.btn_wifi.setStyleSheet(btn_style)
        self.btn_wifi.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_wifi.clicked.connect(lambda: self._open_settings("ms-settings:network-wifi"))
        layout.addWidget(self.btn_wifi)

        # 2. Bluetooth
        self.btn_bt = QPushButton("ᛒ Bluetooth", self)
        self.btn_bt.setStyleSheet(btn_style)
        self.btn_bt.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_bt.clicked.connect(lambda: self._open_settings("ms-settings:bluetooth"))
        layout.addWidget(self.btn_bt)

        # 3. Night Light
        self.btn_night = QPushButton("🌙 Night Light", self)
        self.btn_night.setStyleSheet(btn_style)
        self.btn_night.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_night.clicked.connect(lambda: self._open_settings("ms-settings:nightlight"))
        layout.addWidget(self.btn_night)

        # 4. Battery Status
        self.btn_battery = QPushButton("🔋 --%", self)
        self.btn_battery.setStyleSheet(btn_style)
        self.btn_battery.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_battery.clicked.connect(lambda: self._open_settings("ms-settings:batterysaver"))
        layout.addWidget(self.btn_battery)

        self._update_battery()

    def _open_settings(self, uri: str) -> None:
        try:
            logger.info("Opening Windows setting: %s", uri)
            os.system(f"start {uri}")
        except Exception as e:
            logger.error("Failed opening setting URI %s: %s", uri, e)

    def _update_battery(self) -> None:
        pct = get_battery_percent()
        on_bat = is_on_battery()
        icon = "🔋" if on_bat else "⚡"
        txt = f"{icon} {pct}%" if pct >= 0 else f"{icon} AC"
        self.btn_battery.setText(txt)
