"""Dynamic path resolution for Neon Eternal.

Ensures all user configuration, logs, and cache data are stored inside
%APPDATA%\\NeonEternal, avoiding hardcoded paths or writing into Program Files.
"""

from __future__ import annotations
import os
import sys
from pathlib import Path

APP_NAME = "NeonEternal"


def get_appdata_dir() -> Path:
    """Return the base directory for Neon Eternal in %APPDATA%."""
    appdata_env = os.getenv("APPDATA")
    if appdata_env:
        base = Path(appdata_env) / APP_NAME
    else:
        base = Path.home() / "AppData" / "Roaming" / APP_NAME

    base.mkdir(parents=True, exist_ok=True)
    return base


def get_logs_dir() -> Path:
    """Return the directory for log files."""
    logs = get_appdata_dir() / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    return logs


def get_config_dir() -> Path:
    """Return the directory for configuration files."""
    config = get_appdata_dir() / "config"
    config.mkdir(parents=True, exist_ok=True)
    return config


def get_log_file_path() -> Path:
    """Return the full path to neon_eternal.log."""
    return get_logs_dir() / "neon_eternal.log"


def get_settings_file_path() -> Path:
    """Return the full path to settings.json."""
    return get_config_dir() / "settings.json"


def get_bundle_dir() -> Path:
    """Return base directory whether running from PyInstaller frozen bundle or source."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    # Source execution: directory containing main.py / repo
    return Path(__file__).resolve().parent.parent
