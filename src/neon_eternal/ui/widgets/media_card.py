"""Now Playing & Media Controls Card."""

from __future__ import annotations
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel
from neon_eternal.win32.media import MediaController


class MediaCardWidget(QWidget):
    """Media playback controls with track label and transport buttons."""

    def __init__(self, media_ctrl: MediaController | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.media = media_ctrl or MediaController(self)
        self._init_ui()

    def _init_ui(self) -> None:
        self.setStyleSheet("""
            QWidget {
                background: #141724;
                border-radius: 10px;
                border: 1px solid #232B3F;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(8)

        # Track info
        info_layout = QVBoxLayout()
        info_layout.setSpacing(2)

        self.lbl_title = QLabel("🎵 System Audio", self)
        self.lbl_title.setStyleSheet("color: #FFFFFF; font-weight: bold; font-size: 12px; border: none; background: transparent;")
        info_layout.addWidget(self.lbl_title)

        self.lbl_artist = QLabel("Windows Media Control", self)
        self.lbl_artist.setStyleSheet("color: #7E8B9B; font-size: 10px; border: none; background: transparent;")
        info_layout.addWidget(self.lbl_artist)

        layout.addLayout(info_layout, stretch=1)

        # Transport Buttons
        btn_style = """
            QPushButton {
                background: #1E2336;
                color: #FFFFFF;
                border: 1px solid #2D3750;
                border-radius: 6px;
                font-size: 13px;
                padding: 4px 8px;
            }
            QPushButton:hover {
                background: #2A324D;
                border-color: #00F0FF;
            }
        """

        self.btn_prev = QPushButton("⏮", self)
        self.btn_prev.setStyleSheet(btn_style)
        self.btn_prev.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.clicked.connect(self.media.previous_track)
        layout.addWidget(self.btn_prev)

        self.btn_play = QPushButton("⏯", self)
        self.btn_play.setStyleSheet(btn_style)
        self.btn_play.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_play.clicked.connect(self.media.play_pause)
        layout.addWidget(self.btn_play)

        self.btn_next = QPushButton("⏭", self)
        self.btn_next.setStyleSheet(btn_style)
        self.btn_next.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_next.clicked.connect(self.media.next_track)
        layout.addWidget(self.btn_next)
