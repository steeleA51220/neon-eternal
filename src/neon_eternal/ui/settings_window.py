"""Settings Window for Neon Eternal.

Dark glassmorphism theme matching the notch, tabbed configuration,
and live Apply / OK / Cancel wallpaper and taskbar controllers.
"""

from __future__ import annotations
import ctypes
import os
import subprocess
from pathlib import Path
from typing import Callable

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QColor, QFont
from PyQt6.QtWidgets import (
    QWidget,
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QLabel,
    QPushButton,
    QCheckBox,
    QRadioButton,
    QButtonGroup,
    QLineEdit,
    QFileDialog,
    QSpinBox,
    QDoubleSpinBox,
    QComboBox,
    QGroupBox,
    QFrame,
    QApplication,
)

from neon_eternal.core.logger import get_logger
from neon_eternal.core.config import AppSettings, save_settings
from neon_eternal.core.paths import get_log_file_path, get_config_dir
from neon_eternal.core.wallpaper_manager import WallpaperManager, WallpaperMode
from neon_eternal.win32.startup import get_startup_status, set_startup_status
from neon_eternal.win32.taskbar import is_taskbar_visible

logger = get_logger("NeonEternal.SettingsUI")

DWMWA_USE_IMMERSIVE_DARK_MODE = 20


def apply_dark_title_bar(hwnd: int) -> None:
    """Enable native Windows 10/11 dark title bar for this window."""
    try:
        val = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd,
            DWMWA_USE_IMMERSIVE_DARK_MODE,
            ctypes.byref(val),
            ctypes.sizeof(val),
        )
    except Exception as e:
        logger.debug("Could not set immersive dark mode title bar: %s", e)


class SettingsWindow(QWidget):
    """Main Settings Window with tabbed preferences and live Apply/OK/Cancel."""

    settings_applied = pyqtSignal(AppSettings)  # Live preview (no save)
    settings_saved = pyqtSignal(AppSettings)    # Commit + save

    def __init__(
        self,
        settings: AppSettings,
        wallpaper_mgr: WallpaperManager,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.settings = settings
        self.wallpaper_mgr = wallpaper_mgr

        # Local working copy for pending modifications
        self._working_settings = settings.model_copy(deep=True)

        self._init_window()
        self._init_ui()
        self._load_from_settings()

    def _init_window(self) -> None:
        self.setWindowTitle("Neon Eternal — Settings")
        self.setMinimumSize(560, 480)
        self.resize(580, 520)

        # Apply dark title bar after handle is created
        self.setStyleSheet("""
            QWidget {
                background-color: #0E111A;
                color: #DDE2F0;
                font-family: 'Segoe UI';
                font-size: 13px;
            }
            QTabWidget::pane {
                border: 1px solid #232B3F;
                background: #121622;
                border-radius: 8px;
                padding: 12px;
            }
            QTabBar::tab {
                background: #171B2B;
                color: #8C99B2;
                padding: 8px 16px;
                margin-right: 4px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                border: 1px solid #232B3F;
                border-bottom: none;
            }
            QTabBar::tab:selected {
                background: #121622;
                color: #00F0FF;
                border-top: 2px solid #00F0FF;
                font-weight: bold;
            }
            QGroupBox {
                border: 1px solid #252D42;
                border-radius: 6px;
                margin-top: 12px;
                padding-top: 14px;
                font-weight: bold;
                color: #00F0FF;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QLineEdit, QSpinBox, QComboBox {
                background: #181D2E;
                color: #FFFFFF;
                border: 1px solid #2B354D;
                border-radius: 6px;
                padding: 6px 10px;
            }
            QLineEdit:focus, QSpinBox:focus, QComboBox:focus {
                border-color: #00F0FF;
            }
            QPushButton {
                background: #1B2133;
                color: #FFFFFF;
                border: 1px solid #2E3852;
                border-radius: 6px;
                padding: 6px 16px;
                font-weight: 500;
            }
            QPushButton:hover {
                background: #252D45;
                border-color: #00F0FF;
                color: #00F0FF;
            }
            QCheckBox, QRadioButton {
                spacing: 8px;
            }
            QCheckBox::indicator, QRadioButton::indicator {
                width: 16px;
                height: 16px;
            }
            QCheckBox::indicator:unchecked, QRadioButton::indicator:unchecked {
                border: 1px solid #3A4666;
                background: #151926;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked, QRadioButton::indicator:checked {
                border: 1px solid #00F0FF;
                background: #00F0FF;
                border-radius: 3px;
            }
        """)

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(14)

        # Tab Widget
        self.tabs = QTabWidget(self)
        self.tab_wallpaper = self._create_wallpaper_tab()
        self.tab_notch = self._create_notch_tab()
        self.tab_taskbar = self._create_taskbar_tab()
        self.tab_general = self._create_general_tab()

        self.tabs.addTab(self.tab_wallpaper, "🖼️ Wallpaper")
        self.tabs.addTab(self.tab_notch, "🌌 Dynamic Island")
        self.tabs.addTab(self.tab_taskbar, "🛡️ Taskbar")
        self.tabs.addTab(self.tab_general, "⚙️ General")

        main_layout.addWidget(self.tabs)

        # Bottom Action Bar (Apply / OK / Cancel)
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(10)

        # Emergency Restore Taskbar button on bottom left
        self.btn_emergency_tb = QPushButton("🛡️ Restore Taskbar", self)
        self.btn_emergency_tb.setStyleSheet("""
            QPushButton {
                background: #2B1522;
                color: #FF5577;
                border: 1px solid #5C223A;
            }
            QPushButton:hover {
                background: #3B1C2E;
                color: #FF7799;
                border-color: #FF0055;
            }
        """)
        self.btn_emergency_tb.clicked.connect(self._on_emergency_restore)
        bottom_bar.addWidget(self.btn_emergency_tb)

        bottom_bar.addStretch()

        self.btn_apply = QPushButton("Apply", self)
        self.btn_apply.setToolTip("Preview changes live without saving to settings.json")
        self.btn_apply.clicked.connect(self.on_apply)
        bottom_bar.addWidget(self.btn_apply)

        self.btn_ok = QPushButton("OK", self)
        self.btn_ok.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0099AA, stop:1 #CC0066);
                color: #FFFFFF;
                border: 1px solid #00F0FF;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00BBDD, stop:1 #EE0077);
            }
        """)
        self.btn_ok.setToolTip("Commit changes, save to settings.json, and close")
        self.btn_ok.clicked.connect(self.on_ok)
        bottom_bar.addWidget(self.btn_ok)

        self.btn_cancel = QPushButton("Cancel", self)
        self.btn_cancel.setToolTip("Revert preview and close without saving")
        self.btn_cancel.clicked.connect(self.on_cancel)
        bottom_bar.addWidget(self.btn_cancel)

        main_layout.addLayout(bottom_bar)

    def _create_wallpaper_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)

        # Mode Selection
        grp_mode = QGroupBox("Desktop Wallpaper Mode", widget)
        mode_layout = QVBoxLayout(grp_mode)

        self.bg_mode = QButtonGroup(widget)
        self.rb_keep = QRadioButton("Keep Current Windows Wallpaper", grp_mode)
        self.rb_static = QRadioButton("Normal Static Wallpaper (.jpg / .png / .webp)", grp_mode)
        self.rb_live = QRadioButton("Live Motion Wallpaper (.mp4 / .webm via WorkerW & VLC)", grp_mode)

        self.bg_mode.addButton(self.rb_keep, 0)
        self.bg_mode.addButton(self.rb_static, 1)
        self.bg_mode.addButton(self.rb_live, 2)

        mode_layout.addWidget(self.rb_keep)
        mode_layout.addWidget(self.rb_static)
        mode_layout.addWidget(self.rb_live)
        layout.addWidget(grp_mode)

        # Static file selector
        grp_static = QGroupBox("Static Wallpaper Image", widget)
        static_layout = QHBoxLayout(grp_static)
        self.txt_static_path = QLineEdit(grp_static)
        self.txt_static_path.setPlaceholderText("Select image file path...")
        self.btn_browse_static = QPushButton("Browse...", grp_static)
        self.btn_browse_static.clicked.connect(self._browse_static_image)
        static_layout.addWidget(self.txt_static_path)
        static_layout.addWidget(self.btn_browse_static)
        layout.addWidget(grp_static)

        # Live motion file selector
        grp_live = QGroupBox("Live Motion Wallpaper Video", widget)
        live_layout = QVBoxLayout(grp_live)
        live_file_row = QHBoxLayout()
        self.txt_live_path = QLineEdit(grp_live)
        self.txt_live_path.setPlaceholderText("Select video file path (.mp4, .webm)...")
        self.btn_browse_live = QPushButton("Browse...", grp_live)
        self.btn_browse_live.clicked.connect(self._browse_live_video)
        live_file_row.addWidget(self.txt_live_path)
        live_file_row.addWidget(self.btn_browse_live)
        live_layout.addLayout(live_file_row)

        # Power & performance checkboxes
        self.chk_pause_battery = QCheckBox("Auto-pause live wallpaper on Battery power", grp_live)
        self.chk_pause_fullscreen = QCheckBox("Auto-pause live wallpaper when Fullscreen app/game is active", grp_live)
        live_layout.addWidget(self.chk_pause_battery)
        live_layout.addWidget(self.chk_pause_fullscreen)
        layout.addWidget(grp_live)

        layout.addStretch()
        return widget

    def _create_notch_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)

        grp_general = QGroupBox("Dynamic Island Visibility", widget)
        gen_layout = QVBoxLayout(grp_general)
        self.chk_notch_enabled = QCheckBox("Enable Top Dynamic Island Overlay", grp_general)
        self.chk_notch_autohide = QCheckBox("Auto-hide when Fullscreen app/game is active", grp_general)
        gen_layout.addWidget(self.chk_notch_enabled)
        gen_layout.addWidget(self.chk_notch_autohide)
        layout.addWidget(grp_general)

        # Dimensions
        grp_dims = QGroupBox("Dimensions (Pixels)", widget)
        dims_layout = QHBoxLayout(grp_dims)

        v1 = QVBoxLayout()
        v1.addWidget(QLabel("Collapsed Width:"))
        self.spn_c_width = QSpinBox(grp_dims)
        self.spn_c_width.setRange(120, 450)
        v1.addWidget(self.spn_c_width)
        dims_layout.addLayout(v1)

        v2 = QVBoxLayout()
        v2.addWidget(QLabel("Collapsed Height:"))
        self.spn_c_height = QSpinBox(grp_dims)
        self.spn_c_height.setRange(24, 60)
        v2.addWidget(self.spn_c_height)
        dims_layout.addLayout(v2)

        v3 = QVBoxLayout()
        v3.addWidget(QLabel("Expanded Width:"))
        self.spn_e_width = QSpinBox(grp_dims)
        self.spn_e_width.setRange(300, 700)
        v3.addWidget(self.spn_e_width)
        dims_layout.addLayout(v3)

        v4 = QVBoxLayout()
        v4.addWidget(QLabel("Expanded Height:"))
        self.spn_e_height = QSpinBox(grp_dims)
        self.spn_e_height.setRange(200, 700)
        v4.addWidget(self.spn_e_height)
        dims_layout.addLayout(v4)

        layout.addWidget(grp_dims)

        # Neon Accents
        grp_colors = QGroupBox("Neon Accent Colors (Hex)", widget)
        col_layout = QHBoxLayout(grp_colors)
        col_layout.addWidget(QLabel("Primary Glow:"))
        self.txt_accent_color = QLineEdit(grp_colors)
        col_layout.addWidget(self.txt_accent_color)
        col_layout.addWidget(QLabel("Secondary:"))
        self.txt_secondary_color = QLineEdit(grp_colors)
        col_layout.addWidget(self.txt_secondary_color)
        layout.addWidget(grp_colors)

        layout.addStretch()
        return widget

    def _create_taskbar_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)

        grp_tb = QGroupBox("Windows Taskbar Control", widget)
        tb_layout = QVBoxLayout(grp_tb)

        self.chk_tb_hidden = QCheckBox("Hide Windows Taskbar (Shell_TrayWnd & Secondary)", grp_tb)
        tb_layout.addWidget(self.chk_tb_hidden)

        int_row = QHBoxLayout()
        int_row.addWidget(QLabel("Explorer Watchdog Check Interval (seconds):"))
        self.spn_watchdog_interval = QDoubleSpinBox(grp_tb)
        self.spn_watchdog_interval.setRange(0.5, 10.0)
        self.spn_watchdog_interval.setSingleStep(0.5)
        int_row.addWidget(self.spn_watchdog_interval)
        tb_layout.addLayout(int_row)

        hk_row = QHBoxLayout()
        hk_row.addWidget(QLabel("Emergency Restore Hotkey:"))
        self.txt_hotkey = QLineEdit("Ctrl+Alt+T", grp_tb)
        self.txt_hotkey.setReadOnly(True)
        hk_row.addWidget(self.txt_hotkey)
        tb_layout.addLayout(hk_row)

        layout.addWidget(grp_tb)

        info_box = QLabel(
            "🛡️ Fail-Safe Protection Active:\n"
            "• Press Ctrl+Alt+T at any time to restore the taskbar immediately.\n"
            "• Taskbar automatically restores during UAC prompts and Windows lock screen.\n"
            "• Standalone background watchdog subprocess will restore taskbar on app crash.",
            widget,
        )
        info_box.setStyleSheet("color: #7A89A6; font-size: 11px; padding: 8px; line-height: 1.4;")
        layout.addWidget(info_box)

        layout.addStretch()
        return widget

    def _create_general_tab(self) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(12)

        grp_startup = QGroupBox("System Startup & Tray", widget)
        st_layout = QVBoxLayout(grp_startup)

        self.chk_startup = QCheckBox("Launch Neon Eternal on Windows Startup", grp_startup)
        self.chk_close_tray = QCheckBox("Closing Settings window minimizes to System Tray", grp_startup)
        st_layout.addWidget(self.chk_startup)
        st_layout.addWidget(self.chk_close_tray)
        layout.addWidget(grp_startup)

        grp_diag = QGroupBox("Diagnostics & Logs", widget)
        diag_layout = QHBoxLayout(grp_diag)

        btn_open_log = QPushButton("📄 Open Log File", grp_diag)
        btn_open_log.clicked.connect(self._open_log_file)
        btn_open_config = QPushButton("📁 Open Config Folder", grp_diag)
        btn_open_config.clicked.connect(self._open_config_folder)

        diag_layout.addWidget(btn_open_log)
        diag_layout.addWidget(btn_open_config)
        layout.addWidget(grp_diag)

        layout.addStretch()
        return widget

    def _load_from_settings(self) -> None:
        """Populate UI widgets from current settings."""
        s = self.settings

        # Wallpaper
        if s.wallpaper.mode == "static":
            self.rb_static.setChecked(True)
        elif s.wallpaper.mode == "live":
            self.rb_live.setChecked(True)
        else:
            self.rb_keep.setChecked(True)

        self.txt_static_path.setText(s.wallpaper.static_path)
        self.txt_live_path.setText(s.wallpaper.live_path)
        self.chk_pause_battery.setChecked(s.wallpaper.pause_on_battery)
        self.chk_pause_fullscreen.setChecked(s.wallpaper.pause_on_fullscreen)

        # Notch
        self.chk_notch_enabled.setChecked(s.notch.enabled)
        self.chk_notch_autohide.setChecked(s.notch.auto_hide_fullscreen)
        self.spn_c_width.setValue(s.notch.collapsed_width)
        self.spn_c_height.setValue(s.notch.collapsed_height)
        self.spn_e_width.setValue(s.notch.expanded_width)
        self.spn_e_height.setValue(s.notch.expanded_height)
        self.txt_accent_color.setText(s.notch.accent_color)
        self.txt_secondary_color.setText(s.notch.secondary_accent)

        # Taskbar
        self.chk_tb_hidden.setChecked(s.taskbar.hidden)
        self.spn_watchdog_interval.setValue(s.taskbar.watchdog_interval_sec)

        # General
        self.chk_startup.setChecked(get_startup_status())
        self.chk_close_tray.setChecked(s.general.close_to_tray)

    def _collect_working_settings(self) -> AppSettings:
        """Harvest input from UI widgets into an AppSettings copy."""
        s = self.settings.model_copy(deep=True)

        # Wallpaper
        if self.rb_static.isChecked():
            s.wallpaper.mode = "static"
        elif self.rb_live.isChecked():
            s.wallpaper.mode = "live"
        else:
            s.wallpaper.mode = "keep"

        s.wallpaper.static_path = self.txt_static_path.text().strip()
        s.wallpaper.live_path = self.txt_live_path.text().strip()
        s.wallpaper.pause_on_battery = self.chk_pause_battery.isChecked()
        s.wallpaper.pause_on_fullscreen = self.chk_pause_fullscreen.isChecked()

        # Notch
        s.notch.enabled = self.chk_notch_enabled.isChecked()
        s.notch.auto_hide_fullscreen = self.chk_notch_autohide.isChecked()
        s.notch.collapsed_width = self.spn_c_width.value()
        s.notch.collapsed_height = self.spn_c_height.value()
        s.notch.expanded_width = self.spn_e_width.value()
        s.notch.expanded_height = self.spn_e_height.value()
        s.notch.accent_color = self.txt_accent_color.text().strip() or "#00F0FF"
        s.notch.secondary_accent = self.txt_secondary_color.text().strip() or "#FF007F"

        # Taskbar
        s.taskbar.hidden = self.chk_tb_hidden.isChecked()
        s.taskbar.watchdog_interval_sec = self.spn_watchdog_interval.value()

        # General
        s.general.start_on_boot = self.chk_startup.isChecked()
        s.general.close_to_tray = self.chk_close_tray.isChecked()

        return s

    def on_apply(self) -> None:
        """Apply changes live as preview (no save to disk)."""
        logger.info("Applying settings live preview.")
        self._working_settings = self._collect_working_settings()

        # Apply wallpaper preview
        wp = self._working_settings.wallpaper
        target_path = wp.static_path if wp.mode == "static" else wp.live_path
        self.wallpaper_mgr.apply_preview(wp.mode, target_path)

        # Emit preview signal
        self.settings_applied.emit(self._working_settings)

    def on_ok(self) -> None:
        """Commit changes, save to settings.json, and close."""
        logger.info("Committing and saving settings.")
        self._working_settings = self._collect_working_settings()

        # Commit wallpaper
        wp = self._working_settings.wallpaper
        target_path = wp.static_path if wp.mode == "static" else wp.live_path
        self.wallpaper_mgr.commit(wp.mode, target_path)

        # Update startup registry
        set_startup_status(self._working_settings.general.start_on_boot)

        # Copy back to main settings and save
        self.settings.__dict__.update(self._working_settings.__dict__)
        save_settings(self.settings)

        self.settings_saved.emit(self.settings)
        self.close()

    def on_cancel(self) -> None:
        """Revert preview changes and close."""
        logger.info("Canceling settings edits; reverting preview.")
        self.wallpaper_mgr.cancel()
        self._load_from_settings()
        self.close()

    def _on_emergency_restore(self) -> None:
        from neon_eternal.win32.taskbar import show_taskbar
        show_taskbar()
        self.chk_tb_hidden.setChecked(False)

    def _browse_static_image(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Wallpaper Image",
            "",
            "Images (*.jpg *.jpeg *.png *.bmp *.webp)",
        )
        if path:
            self.txt_static_path.setText(path)
            self.rb_static.setChecked(True)

    def _browse_live_video(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Live Wallpaper Video",
            "",
            "Videos (*.mp4 *.webm *.avi *.mkv)",
        )
        if path:
            self.txt_live_path.setText(path)
            self.rb_live.setChecked(True)

    def _open_log_file(self) -> None:
        log_file = get_log_file_path()
        if log_file.exists():
            os.system(f'notepad.exe "{log_file}"')

    def _open_config_folder(self) -> None:
        config_dir = get_config_dir()
        if config_dir.exists():
            os.system(f'explorer.exe "{config_dir}"')

    def showEvent(self, event) -> None:
        super().showEvent(event)
        # Apply dark title bar once native HWND is ready
        hwnd = int(self.winId())
        apply_dark_title_bar(hwnd)

    def closeEvent(self, event) -> None:
        if self.settings.general.close_to_tray:
            # Just hide window
            self.hide()
            event.ignore()
        else:
            event.accept()
