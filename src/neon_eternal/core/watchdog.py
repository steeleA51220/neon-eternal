"""Independent Watchdog Subprocess for Neon Eternal.

Monitors the parent Neon Eternal process. If the main process terminates,
crashes, or is killed without restoring the taskbar, this watchdog
automatically restores Shell_TrayWnd and all secondary taskbars, then exits.
"""

from __future__ import annotations
import ctypes
from ctypes import wintypes
import os
import sys
import time
from pathlib import Path

# Ensure src/ is on sys.path
_SRC_DIR = Path(__file__).resolve().parent.parent.parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from neon_eternal.core.logger import setup_logging, get_logger
from neon_eternal.win32.taskbar import show_taskbar

logger = get_logger("NeonEternal.WatchdogProcess")

SYNCHRONIZE = 0x00100000
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
WAIT_TIMEOUT = 0x00000102
WAIT_OBJECT_0 = 0x00000000
INFINITE = 0xFFFFFFFF


def monitor_parent_process(parent_pid: int) -> None:
    """Monitor parent PID until termination, then restore taskbar immediately."""
    setup_logging()
    logger.info("Watchdog subprocess started. Monitoring parent PID %s", parent_pid)

    kernel32 = ctypes.windll.kernel32
    h_process = kernel32.OpenProcess(
        SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION,
        False,
        parent_pid,
    )

    if not h_process:
        logger.warning("Could not open handle to parent PID %s (already exited?). Restoring taskbar.", parent_pid)
        show_taskbar()
        return

    try:
        # Loop with short timeouts so we can periodically check desktop state
        while True:
            # Wait up to 1000ms
            wait_res = kernel32.WaitForSingleObject(h_process, 1000)
            if wait_res == WAIT_OBJECT_0:
                logger.warning("Parent process PID %s has terminated! Restoring Windows taskbar immediately...", parent_pid)
                show_taskbar()
                break
            elif wait_res == WAIT_TIMEOUT:
                # Parent still alive, continue waiting
                continue
            else:
                logger.warning("WaitForSingleObject returned unexpected code 0x%X. Restoring taskbar.", wait_res)
                show_taskbar()
                break
    except Exception as e:
        logger.error("Exception in watchdog monitor loop: %s", e)
        show_taskbar()
    finally:
        kernel32.CloseHandle(h_process)
        logger.info("Watchdog subprocess finished and exiting.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python -m neon_eternal.core.watchdog <parent_pid>")
        sys.exit(1)

    try:
        pid = int(sys.argv[1])
        monitor_parent_process(pid)
    except ValueError:
        print("Invalid PID provided.")
        sys.exit(1)
