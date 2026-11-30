"""Pydantic-based configuration model with automated schema migrations.

Configuration is saved in %APPDATA%\\NeonEternal\\config\\settings.json.
Provides schema validation, default fallbacks, and atomic file saving.
"""

from __future__ import annotations
import json
import os
import tempfile
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, Field
from neon_eternal.core.paths import get_settings_file_path
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Config")

CURRENT_SCHEMA_VERSION = 1


class NotchSettings(BaseModel):
    enabled: bool = Field(default=True, description="Whether the top dynamic island is enabled")
    accent_color: str = Field(default="#00F0FF", description="Primary neon glow color (Hex)")
    secondary_accent: str = Field(default="#FF007F", description="Secondary neon accent (Hex)")
    target_monitor: int = Field(default=0, description="Monitor index to dock the island (0=Primary)")
    collapsed_width: int = Field(default=220, ge=120, le=500, description="Collapsed pill width in pixels")
    collapsed_height: int = Field(default=34, ge=24, le=60, description="Collapsed pill height in pixels")
    expanded_width: int = Field(default=440, ge=300, le=800, description="Expanded panel width in pixels")
    expanded_height: int = Field(default=380, ge=200, le=800, description="Expanded panel height in pixels")
    auto_hide_fullscreen: bool = Field(default=True, description="Auto-hide when fullscreen apps are running")
    acrylic_opacity: float = Field(default=0.75, ge=0.1, le=1.0, description="Glass opacity factor")


class TaskbarSettings(BaseModel):
    hidden: bool = Field(default=False, description="Whether taskbar is toggled hidden")
    watchdog_interval_sec: float = Field(default=2.0, ge=0.5, le=10.0, description="Watchdog check interval")
    hotkey: str = Field(default="Ctrl+Alt+T", description="Emergency taskbar restore hotkey")


class WallpaperSettings(BaseModel):
    mode: Literal["keep", "static", "live"] = Field(
        default="keep",
        description="Active desktop wallpaper mode",
    )
    static_path: str = Field(default="", description="Path to static image (.jpg, .png, .webp)")
    live_path: str = Field(default="", description="Path to video file (.mp4, .webm)")
    pause_on_battery: bool = Field(default=True, description="Pause live motion wallpaper when on battery")
    pause_on_fullscreen: bool = Field(default=True, description="Pause live motion wallpaper when fullscreen app active")


class GeneralSettings(BaseModel):
    start_on_boot: bool = Field(default=False, description="Launch on Windows startup")
    first_run: bool = Field(default=True, description="Whether this is the first execution")
    close_to_tray: bool = Field(default=True, description="Closing settings window minimizes to tray")


class AppSettings(BaseModel):
    schema_version: int = Field(default=CURRENT_SCHEMA_VERSION, description="Configuration schema version")
    notch: NotchSettings = Field(default_factory=NotchSettings)
    taskbar: TaskbarSettings = Field(default_factory=TaskbarSettings)
    wallpaper: WallpaperSettings = Field(default_factory=WallpaperSettings)
    general: GeneralSettings = Field(default_factory=GeneralSettings)


def migrate_settings(raw: dict) -> dict:
    """Migrate legacy configuration dictionaries to the current schema version."""
    version = raw.get("schema_version", 1)

    # Future migrations can be placed here:
    # if version == 1:
    #     raw["new_field"] = "default"
    #     version = 2
    # raw["schema_version"] = CURRENT_SCHEMA_VERSION

    return raw


def load_settings(path: Path | None = None) -> AppSettings:
    """Load settings from JSON file with validation and schema migration."""
    if path is None:
        path = get_settings_file_path()

    if not path.exists():
        logger.info("Settings file not found at %s. Creating with default settings.", path)
        default_settings = AppSettings()
        save_settings(default_settings, path)
        return default_settings

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        migrated_data = migrate_settings(data)
        settings = AppSettings.model_validate(migrated_data)
        return settings
    except Exception as e:
        logger.error("Failed to load/validate settings from %s (%s). Falling back to defaults.", path, e)
        # Backup corrupted file
        try:
            corrupt_path = path.with_suffix(".json.corrupt")
            if path.exists():
                path.replace(corrupt_path)
                logger.warning("Corrupted settings backed up to %s", corrupt_path)
        except Exception:
            pass

        default_settings = AppSettings()
        save_settings(default_settings, path)
        return default_settings


def save_settings(settings: AppSettings, path: Path | None = None) -> bool:
    """Save settings atomically using a temporary file to avoid corruption."""
    if path is None:
        path = get_settings_file_path()

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        json_data = settings.model_dump_json(indent=2)

        # Atomic write: write to temp file in same directory, then rename
        temp_dir = path.parent
        with tempfile.NamedTemporaryFile("w", dir=temp_dir, delete=False, encoding="utf-8") as tf:
            tf.write(json_data)
            temp_name = tf.name

        os.replace(temp_name, path)
        logger.info("Settings successfully saved to %s", path)
        return True
    except Exception as e:
        logger.error("Error saving settings to %s: %s", path, e)
        return False
