"""Rotating logging infrastructure for Neon Eternal.

Logs to %APPDATA%\\NeonEternal\\logs\\neon_eternal.log
File size limit: 1MB with 3 backup rotations.
Thread-safe and safe against write permissions errors.
"""

from __future__ import annotations
import logging
from logging.handlers import RotatingFileHandler
import sys
from neon_eternal.core.paths import get_log_file_path

LOG_MAX_BYTES = 1 * 1024 * 1024  # 1 MB
LOG_BACKUP_COUNT = 3
_INITIALIZED = False


def setup_logging(level: int = logging.INFO) -> None:
    """Initialize root and application loggers with console and rotating file output."""
    global _INITIALIZED
    if _INITIALIZED:
        return

    log_path = get_log_file_path()

    formatter = logging.Formatter(
        fmt="[%(asctime)s] [%(levelname)-7s] [%(threadName)s] [%(name)s]: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    # Clear existing handlers if any
    root_logger.handlers.clear()

    # 1. Console / Stdout handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # 2. Rotating File Handler
    try:
        file_handler = RotatingFileHandler(
            filename=str(log_path),
            maxBytes=LOG_MAX_BYTES,
            backupCount=LOG_BACKUP_COUNT,
            encoding="utf-8",
            delay=True,
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
    except Exception as e:
        console_handler.handle(
            logging.LogRecord(
                name="NeonEternal.Logger",
                level=logging.ERROR,
                pathname=__file__,
                lineno=50,
                msg=f"Failed to initialize rotating file handler at {log_path}: {e}",
                args=(),
                exc_info=None,
            )
        )

    _INITIALIZED = True
    logging.getLogger("NeonEternal").info("Neon Eternal logging initialized. Log target: %s", log_path)


def get_logger(name: str = "NeonEternal") -> logging.Logger:
    """Convenience getter for named loggers."""
    if not _INITIALIZED:
        setup_logging()
    return logging.getLogger(name)
