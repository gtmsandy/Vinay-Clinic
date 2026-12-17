"""Rate limiting abstraction: bounded in-memory (dev) & PostgreSQL-backed (multi-process prod)."""

import hashlib
import threading
import time
from collections import OrderedDict, deque
from dataclasses import dataclass
from typing import Protocol

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.errors import AppError


@dataclass(frozen=True)
class RateLimitPolicy:
    """Rate limit policy configuration."""

    name: str
    max_requests: int
    window_seconds: int


POLICIES: dict[str, RateLimitPolicy] = {
    "auth": RateLimitPolicy(name="auth", max_requests=20, window_seconds=60),
    "otp": RateLimitPolicy(name="otp", max_requests=5, window_seconds=300),
    "patient_search": RateLimitPolicy(name="patient_search", max_requests=60, window_seconds=60),
    "webhook": RateLimitPolicy(name="webhook", max_requests=120, window_seconds=60),
    "general": RateLimitPolicy(name="general", max_requests=120, window_seconds=60),
}


class RateLimiterBackend(Protocol):
    """Protocol for rate limit backends."""

    def check_and_record(self, key: str, policy: RateLimitPolicy) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        ...


class MemoryRateLimiter:
    """Bounded single-process sliding-window rate limiter for local development & tests."""

    def __init__(self, max_keys: int = 10_000) -> None:
        self._max_keys = max_keys
        self._lock = threading.Lock()
        self._buckets: OrderedDict[str, deque[float]] = OrderedDict()

    def clear(self) -> None:
        with self._lock:
            self._buckets.clear()

    def check_and_record(self, key: str, policy: RateLimitPolicy) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - policy.window_seconds

        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                if len(self._buckets) >= self._max_keys:
                    self._buckets.popitem(last=False)
                bucket = deque()
                self._buckets[key] = bucket
            else:
                self._buckets.move_to_end(key)

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= policy.max_requests:
                retry_after = max(1, int(bucket[0] + policy.window_seconds - now) + 1)
                return False, retry_after

            bucket.append(now)
            return True, 0


class PostgresRateLimiter:
    """PostgreSQL-backed fixed-window counter for multi-process production coordination."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def check_and_record(self, key: str, policy: RateLimitPolicy) -> tuple[bool, int]:
        now = int(time.time())
        window_start = now - (now % policy.window_seconds)
        expires_at = window_start + policy.window_seconds

        row = self._db.execute(
            text(
                """
                INSERT INTO rate_limit_buckets (
                    bucket_key, window_start_epoch, request_count, expires_at_epoch
                )
                VALUES (:bucket_key, :window_start, 1, :expires_at)
                ON CONFLICT (bucket_key, window_start_epoch)
                DO UPDATE SET request_count = rate_limit_buckets.request_count + 1
                RETURNING request_count
                """
            ),
            {
                "bucket_key": key,
                "window_start": window_start,
                "expires_at": expires_at,
            },
        ).one()
        count = int(row[0])
        if count > policy.max_requests:
            retry_after = max(1, expires_at - now)
            return False, retry_after
        return True, 0


_memory_limiter = MemoryRateLimiter()


def get_memory_limiter() -> MemoryRateLimiter:
    """Return shared single-process memory limiter instance."""
    return _memory_limiter


def build_rate_limit_key(request: Request, policy_name: str, actor_id: str | None = None) -> str:
    """Compose key from endpoint policy, client IP, and optional authenticated actor ID."""
    client_ip = request.client.host if request.client else "unknown"
    raw = f"{policy_name}:{client_ip}:{actor_id or 'anon'}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:48]


def enforce_rate_limit(
    request: Request,
    policy_name: str,
    *,
    backend: str = "memory",
    db: Session | None = None,
    actor_id: str | None = None,
) -> None:
    """Enforce rate limit policy or raise HTTP 429 AppError."""
    policy = POLICIES[policy_name]
    key = build_rate_limit_key(request, policy_name, actor_id=actor_id)

    if backend == "postgres":
        if db is None:
            raise AppError(
                code="RATE_LIMITER_MISCONFIGURED",
                message="Rate limit backend unavailable.",
                status_code=503,
            )
        allowed, retry_after = PostgresRateLimiter(db).check_and_record(key, policy)
    else:
        allowed, retry_after = _memory_limiter.check_and_record(key, policy)

    if not allowed:
        raise AppError(
            code="RATE_LIMIT_EXCEEDED",
            message=f"Too many requests. Please retry after {retry_after} seconds.",
            status_code=429,
        )
