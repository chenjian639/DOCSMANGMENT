"""
Snowflake ID Generator.

41-bit millisecond timestamp (from custom epoch 2025-01-01)
10-bit worker ID (0-1023, from env SNOWFLAKE_WORKER_ID)
12-bit sequence number (0-4095, resets each millisecond)

Supports ~409.6万 IDs/sec per worker, ~69 years of IDs.
No auto-increment bottleneck — each insert generates its own ID at application layer.
"""
import threading
import time
from datetime import datetime, timezone
from typing import Optional

# Custom epoch: 2025-01-01 00:00:00 UTC
_EPOCH_MS = int(datetime(2025, 1, 1, tzinfo=timezone.utc).timestamp() * 1000)

WORKER_ID_BITS = 10
SEQUENCE_BITS = 12
MAX_WORKER_ID = (1 << WORKER_ID_BITS) - 1    # 1023
MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1       # 4095


class SnowflakeGenerator:
    """Thread-safe snowflake ID generator."""

    def __init__(self, worker_id: int = 0):
        if worker_id < 0 or worker_id > MAX_WORKER_ID:
            raise ValueError(f"worker_id must be 0-{MAX_WORKER_ID}")
        self._worker_id = worker_id
        self._sequence = 0
        self._last_ms = 0
        self._lock = threading.Lock()

    def next_id(self) -> int:
        """Generate the next unique snowflake ID."""
        with self._lock:
            now_ms = int(time.time() * 1000)
            if now_ms < self._last_ms:
                # Clock regression — spin-wait until caught up
                drift = self._last_ms - now_ms
                if drift < 100:
                    time.sleep(drift / 1000.0)
                    now_ms = int(time.time() * 1000)
                else:
                    raise RuntimeError(f"Clock moved backwards by {drift}ms, refusing to generate ID")

            if now_ms == self._last_ms:
                self._sequence = (self._sequence + 1) & MAX_SEQUENCE
                if self._sequence == 0:
                    # Sequence exhausted this millisecond, wait for next
                    while now_ms <= self._last_ms:
                        now_ms = int(time.time() * 1000)
            else:
                self._sequence = 0

            self._last_ms = now_ms
            return ((now_ms - _EPOCH_MS) << (WORKER_ID_BITS + SEQUENCE_BITS)) | \
                   (self._worker_id << SEQUENCE_BITS) | \
                   self._sequence

    @staticmethod
    def extract_timestamp(snowflake_id: int) -> datetime:
        """Extract creation timestamp from a snowflake ID."""
        ts_ms = (snowflake_id >> (WORKER_ID_BITS + SEQUENCE_BITS)) + _EPOCH_MS
        return datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc)

    @staticmethod
    def extract_worker_id(snowflake_id: int) -> int:
        """Extract worker ID from a snowflake ID."""
        return (snowflake_id >> SEQUENCE_BITS) & MAX_WORKER_ID


# Module-level singleton — worker_id from env or default 0
import os
_worker = int(os.environ.get("SNOWFLAKE_WORKER_ID", "0"))
snowflake = SnowflakeGenerator(worker_id=_worker)
