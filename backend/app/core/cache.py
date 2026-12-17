"""Bounded in-memory TTL cache strictly for public, non-sensitive clinic data."""

import threading
import time
from collections import OrderedDict


class BoundedTTLCache[T]:
    """Thread-safe bounded LRU+TTL cache. NEVER use for patient PHI or auth decisions."""

    def __init__(self, max_items: int = 128, ttl_seconds: int = 60) -> None:
        self._max_items = max_items
        self._ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        self._store: OrderedDict[str, tuple[float, T]] = OrderedDict()

    def get(self, key: str) -> T | None:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if now >= expires_at:
                del self._store[key]
                return None
            self._store.move_to_end(key)
            return value

    def set(self, key: str, value: T) -> None:
        expires_at = time.monotonic() + self._ttl_seconds
        with self._lock:
            if key in self._store:
                self._store.move_to_end(key)
            elif len(self._store) >= self._max_items:
                self._store.popitem(last=False)
            self._store[key] = (expires_at, value)

    def invalidate(self, key: str) -> None:
        with self._lock:
            self._store.pop(key, None)
