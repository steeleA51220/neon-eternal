"""Neon Pill Toggle Switch Widget."""

from __future__ import annotations
from PyQt6.QtCore import Qt, QRectF, QPropertyAnimation, QEasingCurve, pyqtProperty, pyqtSignal
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush
from PyQt6.QtWidgets import QWidget


class NeonToggleSwitch(QWidget):
    """Custom animated neon pill switch."""

    toggled = pyqtSignal(bool)

    def __init__(
        self,
        checked: bool = False,
        active_color: str = "#00F0FF",
        inactive_color: str = "#2A3147",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._checked = checked
        self._active_color = QColor(active_color)
        self._inactive_color = QColor(inactive_color)
        self._handle_position = 1.0 if checked else 0.0

        self.setFixedSize(48, 26)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"handle_position")
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.Type.InOutQuad)

    @pyqtProperty(float)
    def handle_position(self) -> float:
        return self._handle_position

    @handle_position.setter
    def handle_position(self, pos: float) -> None:
        self._handle_position = pos
        self.update()

    def is_checked(self) -> bool:
        return self._checked

    def set_checked(self, checked: bool, animate: bool = True) -> None:
        if self._checked == checked:
            return
        self._checked = checked
        if animate:
            self._anim.stop()
            self._anim.setStartValue(self._handle_position)
            self._anim.setEndValue(1.0 if checked else 0.0)
            self._anim.start()
        else:
            self._handle_position = 1.0 if checked else 0.0
            self.update()
        self.toggled.emit(self._checked)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.set_checked(not self._checked)
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Track background
        rect = QRectF(2, 2, self.width() - 4, self.height() - 4)
        radius = rect.height() / 2

        bg_color = (
            QColor(self._active_color.red(), self._active_color.green(), self._active_color.blue(), 180)
            if self._checked
            else self._inactive_color
        )
        painter.setBrush(QBrush(bg_color))
        painter.setPen(QPen(QColor(0, 240, 255, 100) if self._checked else QColor(60, 70, 95), 1.2))
        painter.drawRoundedRect(rect, radius, radius)

        # Knob handle
        knob_radius = radius - 3
        handle_x = rect.x() + 3 + (rect.width() - 2 * knob_radius - 6) * self._handle_position
        handle_y = rect.y() + 3
        knob_rect = QRectF(handle_x, handle_y, knob_radius * 2, knob_radius * 2)

        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(knob_rect)

        painter.end()
