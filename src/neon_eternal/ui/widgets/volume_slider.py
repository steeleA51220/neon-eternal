"""Custom styled Volume Slider with Mute Toggle."""

from __future__ import annotations
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QSlider, QPushButton, QLabel
from neon_eternal.win32.audio import AudioController


class VolumeControlWidget(QWidget):
    """Horizontal volume slider with mute button and percentage display."""

    volume_changed = pyqtSignal(int)
    mute_toggled = pyqtSignal(bool)

    def __init__(self, audio_ctrl: AudioController | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.audio = audio_ctrl or AudioController(self)
        self._init_ui()
        self._sync_state()

    def _init_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # Mute button
        self.btn_mute = QPushButton("🔊", self)
        self.btn_mute.setFixedSize(32, 32)
        self.btn_mute.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_mute.setStyleSheet("""
            QPushButton {
                background: #1A1F30;
                color: #FFFFFF;
                border: 1px solid #2D3750;
                border-radius: 8px;
                font-size: 14px;
            }
            QPushButton:hover {
                background: #252D45;
                border-color: #00F0FF;
            }
        """)
        self.btn_mute.clicked.connect(self._on_mute_clicked)
        layout.addWidget(self.btn_mute)

        # Slider
        self.slider = QSlider(Qt.Orientation.Horizontal, self)
        self.slider.setRange(0, 100)
        self.slider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 6px;
                background: #1C2233;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F0FF, stop:1 #FF007F);
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #FFFFFF;
                border: 2px solid #00F0FF;
                width: 14px;
                margin-top: -5px;
                margin-bottom: -5px;
                border-radius: 7px;
            }
            QSlider::handle:horizontal:hover {
                background: #00F0FF;
            }
        """)
        self.slider.valueChanged.connect(self._on_slider_moved)
        layout.addWidget(self.slider)

        # Percentage label
        self.lbl_percent = QLabel("50%", self)
        self.lbl_percent.setFixedWidth(36)
        self.lbl_percent.setStyleSheet("color: #A0ABC0; font-size: 12px; font-family: 'Segoe UI';")
        layout.addWidget(self.lbl_percent)

    def _sync_state(self) -> None:
        current_vol = int(self.audio.get_volume() * 100)
        is_muted = self.audio.is_muted()

        self.slider.blockSignals(True)
        self.slider.setValue(current_vol)
        self.slider.blockSignals(False)

        self.lbl_percent.setText(f"{current_vol}%")
        self.btn_mute.setText("🔇" if is_muted else "🔊")

    def _on_slider_moved(self, value: int) -> None:
        self.audio.set_volume(value / 100.0)
        self.lbl_percent.setText(f"{value}%")
        if self.audio.is_muted():
            self.audio.set_muted(False)
            self.btn_mute.setText("🔊")
        self.volume_changed.emit(value)

    def _on_mute_clicked(self) -> None:
        new_state = self.audio.toggle_mute()
        self.btn_mute.setText("🔇" if new_state else "🔊")
        self.mute_toggled.emit(new_state)
