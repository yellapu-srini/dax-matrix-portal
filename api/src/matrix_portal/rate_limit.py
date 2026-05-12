"""Simple per-key token bucket.

In-memory only — good enough for single-instance M0. Swap for Redis once
the portal scales beyond one Cloud Run replica. The interface stays the
same.
"""

from __future__ import annotations

from dataclasses import dataclass
from time import monotonic


@dataclass(slots=True)
class _Bucket:
    tokens: float
    last_refill: float


class TokenBucketLimiter:
    """`capacity` tokens per bucket, refilled at `refill_per_second`.

    `try_consume(key)` returns True if a token was available and
    decremented, False otherwise. Callers decide the response (429).
    """

    def __init__(self, *, capacity: int, refill_per_second: float) -> None:
        if capacity <= 0 or refill_per_second <= 0:
            raise ValueError("capacity and refill_per_second must be positive")
        self._capacity = float(capacity)
        self._refill_per_second = refill_per_second
        self._buckets: dict[str, _Bucket] = {}

    def try_consume(self, key: str, cost: float = 1.0) -> bool:
        now = monotonic()
        bucket = self._buckets.get(key)
        if bucket is None:
            bucket = _Bucket(tokens=self._capacity, last_refill=now)
            self._buckets[key] = bucket
        elapsed = now - bucket.last_refill
        bucket.tokens = min(
            self._capacity, bucket.tokens + elapsed * self._refill_per_second
        )
        bucket.last_refill = now
        if bucket.tokens < cost:
            return False
        bucket.tokens -= cost
        return True
