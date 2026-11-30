"""Windows Startup Registry Manager for Neon Eternal.

Manages the run-at-startup registry key in:
HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Run
All operations are safely wrapped in try/except.
"""

from __future__ import annotations
import sys
import winreg
from pathlib import Path
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.Startup")

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG_NAME = "NeonEternal"


def get_startup_status() -> bool:
    """Check if Neon Eternal is registered to run on Windows startup."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, APP_REG_NAME)
            return bool(val)
    except FileNotFoundError:
        return False
    except Exception as e:
        logger.debug("Failed reading startup registry key: %s", e)
        return False


def set_startup_status(enabled: bool) -> bool:
    """Enable or disable run on Windows startup."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                # If running from compiled exe vs python script
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    # Run main via python
                    main_py = Path(__file__).resolve().parent.parent / "main.py"
                    cmd = f'"{sys.executable}" "{main_py}"'

                winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, cmd)
                logger.info("Enabled startup in registry: %s", cmd)
            else:
                try:
                    winreg.DeleteValue(key, APP_REG_NAME)
                    logger.info("Removed startup entry from registry.")
                except FileNotFoundError:
                    pass
        return True
    except Exception as e:
        logger.error("Error setting startup status to %s: %s", enabled, e)
        return False
