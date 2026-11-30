"""Single-instance application enforcement using QSharedMemory.

Guarantees only one instance of Neon Eternal runs at any given time.
Cleans up shared memory handles cleanly upon exit.
"""

from __future__ import annotations
from PyQt6.QtCore import QSharedMemory
from neon_eternal.core.logger import get_logger

logger = get_logger("NeonEternal.SingleInstance")

SHARED_MEM_KEY = "NeonEternal_SharedMemory_InstanceLock_v1"


class SingleInstanceGuard:
    """Manages QSharedMemory lock to enforce a single running instance."""

    def __init__(self, key: str = SHARED_MEM_KEY) -> None:
        self.key = key
        self._shared_memory: QSharedMemory | None = None
        self._is_locked = False

    def acquire(self) -> bool:
        """Attempt to acquire the single-instance lock.

        Returns:
            True if this is the only running instance, False if already running.
        """
        self._shared_memory = QSharedMemory(self.key)

        # First try to attach to check if a previous instance left it attached
        if self._shared_memory.attach():
            # Memory segment already exists. Detach and report another instance running.
            self._shared_memory.detach()
            logger.warning("Another instance of Neon Eternal is already running (detected via shared memory attach).")
            return False

        # Attempt to create 1 byte of shared memory
        if not self._shared_memory.create(1):
            # If create failed because it already exists
            if self._shared_memory.error() == QSharedMemory.SharedMemoryError.AlreadyExists:
                logger.warning("Another instance of Neon Eternal is already running.")
                return False
            logger.error("Failed to create shared memory for single-instance guard: %s", self._shared_memory.errorString())
            return False

        self._is_locked = True
        logger.info("Single-instance lock successfully acquired.")
        return True

    def release(self) -> None:
        """Release the shared memory lock."""
        if self._shared_memory and self._is_locked:
            self._shared_memory.detach()
            self._is_locked = False
            logger.info("Single-instance lock released.")

    def __enter__(self) -> bool:
        return self.acquire()

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.release()
