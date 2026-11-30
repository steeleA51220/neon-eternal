"""Top Dynamic Island / Notch Overlay for Neon Eternal.

A frameless, translucent, always-on-top glassmorphic pill docked at top-center
of the target monitor with smooth expand/collapse animations and Win32 Acrylic blur.
"""

from __future__ import annotations
from enum import Enum
import math
from PyQt6.QtCore import (
    Qt,
    QRect,
    QPoint,
    QTimer,
    QPropertyAnimation,
    QEasingCurve,
    pyqtProperty,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QPainter,
    QPainterPath,
    QColor,
    QPen,
    QBrush,
    QFont,
    QLinearGradient,
    QRadialGradient,
    QMouseEvent,
    QEnterEvent,
)
from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QGraphicsDropShadowEffect,
    QApplication,
)

from neon_eternal.core.logger import get_logger
from neon_eternal.core.config import AppSettings
from neon_eternal.win32.acrylic import apply_acrylic_effect
from neon_eternal.win32.monitor import MonitorManager
from neon_eternal.win32.fullscreen import is_any_fullscreen_app_active
from neon_eternal.ui.widgets.quick_toggle import NeonToggleSwitch
from neon_eternal.ui.widgets.volume_slider import VolumeControlWidget
from neon_eternal.ui.widgets.quick_actions import QuickActionsWidget
from neon_eternal.ui.widgets.media_card import MediaCardWidget
from neon_eternal.ui.widgets.shortcuts_grid import ShortcutsGridWidget

logger = get_logger("NeonEternal.Island")


class IslandState(Enum):
    COLLAPSED = "collapsed"
    EXPANDING = "expanding"
    EXPANDED = "expanded"
    COLLAPSING = "collapsing"


class DynamicIslandWindow(QWidget):
    """Top-center docked Dynamic Island overlay."""

    state_changed = pyqtSignal(IslandState)
    taskbar_toggle_requested = pyqtSignal()
    open_settings_requested = pyqtSignal()

    def __init__(self, settings: AppSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.settings = settings
        self.island_state = IslandState.COLLAPSED
        self._target_rect = QRect()
        self._is_visible_by_user = settings.notch.enabled
        self._is_hidden_by_fullscreen = False

        # Pulse animation counter for subtle neon glow
        self._glow_phase = 0.0

        # Debounce timer for collapse on mouse leave
        self._collapse_timer = QTimer(self)
        self._collapse_timer.setSingleShot(True)
        self._collapse_timer.setInterval(220)  # 220ms grace period
        self._collapse_timer.timeout.connect(self._do_collapse)

        # Fullscreen monitoring timer (checks every 1s)
        self._fullscreen_timer = QTimer(self)
        self._fullscreen_timer.setInterval(1000)
        self._fullscreen_timer.timeout.connect(self._check_fullscreen)

        # Pulse timer for neon glow
        self._pulse_timer = QTimer(self)
        self._pulse_timer.setInterval(40)  # ~25 fps pulse update
        self._pulse_timer.timeout.connect(self._on_pulse_tick)

        self._init_window_flags()
        self._init_ui()
        self._init_animations()
        self._setup_screen_listeners()

    def _init_window_flags(self) -> None:
        """Configure Qt window flags for frameless top overlay without stealing focus."""
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)

    def _init_ui(self) -> None:
        """Initialize child layout and sub-widgets."""
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(14, 6, 14, 10)

        # 1. Collapsed Header Widget (Always visible)
        self.collapsed_widget = QWidget(self)
        collapsed_layout = QHBoxLayout(self.collapsed_widget)
        collapsed_layout.setContentsMargins(0, 0, 0, 0)
        collapsed_layout.setSpacing(8)

        # Monogram Logo
        self.logo_label = QLabel("NE", self.collapsed_widget)
        self.logo_label.setStyleSheet("color: #00F0FF; font-weight: bold; font-size: 13px; font-family: 'Segoe UI';")
        collapsed_layout.addWidget(self.logo_label)

        # Status text or dot
        self.status_dot = QLabel("●", self.collapsed_widget)
        self.status_dot.setStyleSheet("color: #00FF88; font-size: 10px;")
        collapsed_layout.addWidget(self.status_dot)

        self.pill_title = QLabel("Neon Eternal", self.collapsed_widget)
        self.pill_title.setStyleSheet("color: #DDE2F0; font-size: 12px; font-family: 'Segoe UI';")
        collapsed_layout.addWidget(self.pill_title)
        collapsed_layout.addStretch()

        self.main_layout.addWidget(self.collapsed_widget)

        # 2. Expanded Content Container (Hidden when collapsed)
        self.expanded_container = QWidget(self)
        expanded_layout = QVBoxLayout(self.expanded_container)
        expanded_layout.setContentsMargins(4, 6, 4, 4)
        expanded_layout.setSpacing(8)

        # Header Row: Control Center title + Wallpaper chip + Taskbar switch
        header_row = QHBoxLayout()
        header_row.setSpacing(8)

        self.expanded_title = QLabel("Control Center", self.expanded_container)
        self.expanded_title.setStyleSheet("color: #00F0FF; font-weight: bold; font-size: 13px; font-family: 'Segoe UI';")
        header_row.addWidget(self.expanded_title)

        header_row.addStretch()

        # Wallpaper status jump button
        self.btn_wp_status = QPushButton("🖼️ Wallpaper: Keep", self.expanded_container)
        self.btn_wp_status.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_wp_status.setStyleSheet("""
            QPushButton {
                background: #181C2B;
                color: #A0ABC0;
                border: 1px solid #2B3349;
                border-radius: 6px;
                padding: 3px 8px;
                font-size: 11px;
            }
            QPushButton:hover {
                background: #232A40;
                color: #00F0FF;
                border-color: #00F0FF;
            }
        """)
        self.btn_wp_status.clicked.connect(self.open_settings_requested.emit)
        header_row.addWidget(self.btn_wp_status)

        # Taskbar Hide Toggle
        tb_label = QLabel("Taskbar:", self.expanded_container)
        tb_label.setStyleSheet("color: #A0ABC0; font-size: 11px;")
        header_row.addWidget(tb_label)

        self.switch_taskbar = NeonToggleSwitch(checked=self.settings.taskbar.hidden, parent=self.expanded_container)
        self.switch_taskbar.toggled.connect(lambda chk: self.taskbar_toggle_requested.emit())
        header_row.addWidget(self.switch_taskbar)

        expanded_layout.addLayout(header_row)

        # Volume Slider
        self.volume_ctrl = VolumeControlWidget(parent=self.expanded_container)
        expanded_layout.addWidget(self.volume_ctrl)

        # Quick Actions Row (Wi-Fi, Bluetooth, Night Light, Battery)
        self.quick_actions = QuickActionsWidget(parent=self.expanded_container)
        expanded_layout.addWidget(self.quick_actions)

        # Media Card (Now Playing)
        self.media_card = MediaCardWidget(parent=self.expanded_container)
        expanded_layout.addWidget(self.media_card)

        # Quick Shortcuts Grid
        self.shortcuts_grid = ShortcutsGridWidget(parent=self.expanded_container)
        expanded_layout.addWidget(self.shortcuts_grid)

        self.main_layout.addWidget(self.expanded_container)
        self.expanded_container.setVisible(False)

        # Initial geometry calculation
        self._target_rect = self._calc_collapsed_rect()
        self.setGeometry(self._target_rect)

    def _init_animations(self) -> None:
        """Setup smooth QPropertyAnimation for geometry transitions."""
        self.anim = QPropertyAnimation(self, b"geometry")
        self.anim.setDuration(240)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.anim.finished.connect(self._on_animation_finished)

    def _setup_screen_listeners(self) -> None:
        """Reposition automatically when monitor resolution or layout changes."""
        for screen in QApplication.screens():
            screen.geometryChanged.connect(self._on_screen_geometry_changed)
        QApplication.instance().screenAdded.connect(self._on_screen_added)

    def _on_screen_geometry_changed(self, rect: QRect) -> None:
        logger.info("Screen geometry changed to %s. Re-anchoring Dynamic Island.", rect)
        self.reposition()

    def _on_screen_added(self, screen) -> None:
        screen.geometryChanged.connect(self._on_screen_geometry_changed)
        self.reposition()

    def _calc_collapsed_rect(self) -> QRect:
        return MonitorManager.calculate_top_center_rect(
            width=self.settings.notch.collapsed_width,
            height=self.settings.notch.collapsed_height,
            top_offset=8,
            monitor_index=self.settings.notch.target_monitor,
        )

    def _calc_expanded_rect(self) -> QRect:
        return MonitorManager.calculate_top_center_rect(
            width=self.settings.notch.expanded_width,
            height=self.settings.notch.expanded_height,
            top_offset=8,
            monitor_index=self.settings.notch.target_monitor,
        )

    def set_taskbar_state(self, hidden: bool) -> None:
        """Update taskbar toggle switch state without emitting signal."""
        if hasattr(self, "switch_taskbar"):
            self.switch_taskbar.blockSignals(True)
            self.switch_taskbar.set_checked(hidden, animate=False)
            self.switch_taskbar.blockSignals(False)

    def set_wallpaper_status(self, mode: str) -> None:
        """Update wallpaper status chip text."""
        if hasattr(self, "btn_wp_status"):
            self.btn_wp_status.setText(f"🖼️ Wallpaper: {mode.capitalize()}")

    def reposition(self) -> None:
        """Re-anchor window to current state's target coordinates."""
        target = self._calc_expanded_rect() if self.island_state in (IslandState.EXPANDED, IslandState.EXPANDING) else self._calc_collapsed_rect()
        self.setGeometry(target)
        self.update()

    def expand(self) -> None:
        """Trigger smooth expansion to full interactive panel."""
        self._collapse_timer.stop()
        if self.island_state in (IslandState.EXPANDED, IslandState.EXPANDING):
            return

        self.island_state = IslandState.EXPANDING
        self.state_changed.emit(self.island_state)
        self.expanded_container.setVisible(True)

        target = self._calc_expanded_rect()
        self.anim.stop()
        self.anim.setStartValue(self.geometry())
        self.anim.setEndValue(target)
        self.anim.start()

    def collapse(self) -> None:
        """Request collapse with debounce timer."""
        self._collapse_timer.start()

    def _do_collapse(self) -> None:
        """Perform the collapse animation."""
        if self.island_state in (IslandState.COLLAPSED, IslandState.COLLAPSING):
            return

        self.island_state = IslandState.COLLAPSING
        self.state_changed.emit(self.island_state)

        target = self._calc_collapsed_rect()
        self.anim.stop()
        self.anim.setStartValue(self.geometry())
        self.anim.setEndValue(target)
        self.anim.start()

    def _on_animation_finished(self) -> None:
        if self.island_state == IslandState.EXPANDING:
            self.island_state = IslandState.EXPANDED
            self.state_changed.emit(self.island_state)
        elif self.island_state == IslandState.COLLAPSING:
            self.island_state = IslandState.COLLAPSED
            self.expanded_container.setVisible(False)
            self.state_changed.emit(self.island_state)

    def _on_pulse_tick(self) -> None:
        self._glow_phase = (self._glow_phase + 0.05) % (2 * math.pi)
        self.update()

    def _check_fullscreen(self) -> None:
        """Check for active fullscreen game / video player and auto-hide if needed."""
        if not self.settings.notch.auto_hide_fullscreen:
            return

        my_hwnd = int(self.winId())
        is_fs = is_any_fullscreen_app_active(excluded_hwnds={my_hwnd})

        if is_fs and not self._is_hidden_by_fullscreen:
            self._is_hidden_by_fullscreen = True
            logger.info("Fullscreen application detected. Auto-hiding Dynamic Island.")
            super().hide()
        elif not is_fs and self._is_hidden_by_fullscreen:
            self._is_hidden_by_fullscreen = False
            logger.info("Fullscreen application exited. Restoring Dynamic Island.")
            if self._is_visible_by_user:
                self.show()

    def enterEvent(self, event: QEnterEvent) -> None:
        self.expand()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self.collapse()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            if self.island_state == IslandState.COLLAPSED:
                self.expand()
        super().mousePressEvent(event)

    def show(self) -> None:
        super().show()
        # Apply native Win32 Acrylic blur behind on HWND
        hwnd = int(self.winId())
        apply_acrylic_effect(hwnd, tint_color=(12, 14, 22), alpha=180)
        self._pulse_timer.start()
        self._fullscreen_timer.start()

    def hide(self) -> None:
        self._pulse_timer.stop()
        self._fullscreen_timer.stop()
        super().hide()

    def paintEvent(self, event) -> None:
        """Custom paint engine rendering rounded glassmorphic pill with neon glow border."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect()
        # Inset slightly for border and glow margin
        draw_rect = rect.adjusted(1, 1, -1, -1)
        radius = 16 if self.island_state in (IslandState.COLLAPSED, IslandState.COLLAPSING) else 20

        # Background Path
        path = QPainterPath()
        path.addRoundedRect(
            float(draw_rect.x()),
            float(draw_rect.y()),
            float(draw_rect.width()),
            float(draw_rect.height()),
            radius,
            radius,
        )

        # 1. Base Dark Glass Tint
        # Win32 Acrylic blurs the background behind; this provides dark contrast
        painter.fillPath(path, QColor(14, 17, 26, 215))

        # 2. Subtle Neon Gradient Accent Border
        # Subtle pulsing intensity based on sin(glow_phase)
        pulse = 0.8 + 0.2 * math.sin(self._glow_phase)
        accent_color = QColor(self.settings.notch.accent_color)
        secondary_color = QColor(self.settings.notch.secondary_accent)

        gradient = QLinearGradient(draw_rect.topLeft().toPointF(), draw_rect.bottomRight().toPointF())
        gradient.setColorAt(0.0, QColor(accent_color.red(), accent_color.green(), accent_color.blue(), int(180 * pulse)))
        gradient.setColorAt(0.5, QColor(secondary_color.red(), secondary_color.green(), secondary_color.blue(), int(140 * pulse)))
        gradient.setColorAt(1.0, QColor(accent_color.red(), accent_color.green(), accent_color.blue(), int(180 * pulse)))

        pen = QPen(QBrush(gradient), 1.5)
        painter.setPen(pen)
        painter.drawPath(path)

        painter.end()
