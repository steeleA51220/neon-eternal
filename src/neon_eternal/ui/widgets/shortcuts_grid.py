"""Quick Shortcuts and AI Tools Launcher Grid."""

from __future__ import annotations
import os
import subprocess
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QGridLayout, QPushButton
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Shortcuts")


class ShortcutsGridWidget(QWidget):
    """Grid of quick shortcuts and system utility buttons."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        btn_style = """
            QPushButton {
                background: #121520;
                color: #C0CADB;
                border: 1px solid #202738;
                border-radius: 6px;
                padding: 6px 8px;
                font-family: 'Segoe UI';
                font-size: 11px;
            }
            QPushButton:hover {
                background: #1B2030;
                color: #00F0FF;
                border-color: #00F0FF;
            }
        """

        shortcuts = [
            ("💻 Terminal", "wt.exe", "cmd.exe"),
            ("📝 Notepad", "notepad.exe", None),
            ("🧮 Calculator", "calc.exe", None),
            ("📊 TaskMgr", "taskmgr.exe", None),
        ]

        for i, (label, cmd, fallback) in enumerate(shortcuts):
            btn = QPushButton(label, self)
            btn.setStyleSheet(btn_style)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, c=cmd, f=fallback: self._launch_app(c, f))
            row = i // 2
            col = i % 2
            layout.addWidget(btn, row, col)

    def _launch_app(self, cmd: str, fallback: str | None = None) -> None:
        try:
            logger.info("Launching shortcut command: %s", cmd)
            subprocess.Popen(cmd, shell=True)
        except Exception as e:
            if fallback:
                logger.warning("Failed launching %s (%s). Trying fallback %s", cmd, e, fallback)
                subprocess.Popen(fallback, shell=True)
            else:
                logger.error("Error launching %s: %s", cmd, e)
