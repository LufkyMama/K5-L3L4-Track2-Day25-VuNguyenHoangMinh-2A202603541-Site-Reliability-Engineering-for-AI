"""Gateway reliability policy — THIS is the file you edit (Parts B and C).

The frozen gateway (vlab/gateway.py) imports this module and calls the hooks
below on every request. The starter version runs, but it is naive on purpose:
no retry, no circuit breaker, no per-tenant limit, no load shedding. Measure
it first (`make baseline`, `make chaos`), then improve one hook at a time and
measure again. Keep every change you can justify with a number.

Rules: standard library only; do not import from vlab/; keep hook signatures.
"""
from __future__ import annotations

import random
import threading
import time

# --------------------------------------------------------------------------
# Tunables. The lab reads these; justify each value in REPORT.md.
# --------------------------------------------------------------------------
CONFIG = {
    "primary_model": "main-large",
    "fallback_model": "fallback-small",          # e.g. "fallback-small"; None = no fallback
    "max_attempts": 2,               # total tries per model (1 = no retry)
    "request_timeout_s": 2.0,       # per provider call
    "max_inflight": 12,            # gateway concurrency cap (C)
    "tenant_rate_per_s": 9.0,     # token-bucket refill per tenant, requests/s (C)
    "tenant_burst": 18,            # token-bucket capacity per tenant (C)
    "breaker_failure_threshold": 3,  # consecutive failures that open the breaker (B)
    "breaker_reset_s": 2.0,          # how long the breaker stays open (B)
}


# --------------------------------------------------------------------------
# B1 · Retry with backoff
# --------------------------------------------------------------------------
def backoff_delay(attempt: int, retry_after_s: float | None, rng: random.Random) -> float:
    return max(rng.uniform(0.0, min(0.25, 0.05 * 2 ** max(0, attempt - 1))), retry_after_s or 0.0)

def is_retryable(status: int) -> bool:
    return status in (408, 429, 500, 502, 503, 504)

class CircuitBreaker:
    def __init__(self, failure_threshold: int, reset_s: float):
        self.failure_threshold = failure_threshold
        self.reset_s = reset_s
        self.state = 'closed'
        self.failures = 0
        self.opened_at = 0.0
        self.lock = threading.Lock()

    def allow(self) -> bool:
        with self.lock:
            if self.state == 'closed':
                return True
            if self.state == 'open' and now() - self.opened_at >= self.reset_s:
                self.state = 'half-open'
                return True
            return False

    def record(self, success: bool) -> None:
        with self.lock:
            if self.state == 'open':
                return
            if success:
                self.state = 'closed'
                self.failures = 0
                return
            self.failures += 1
            if self.state == 'half-open' or self.failures >= self.failure_threshold:
                self.state = 'open'
                self.opened_at = now()

class TokenBucket:
    def __init__(self, rate_per_s: float, burst: int):
        self.rate_per_s = rate_per_s
        self.burst = burst
        self.tokens = float(burst)
        self.updated_at = now()
        self.lock = threading.Lock()

    def allow(self) -> bool:
        with self.lock:
            t = now()
            self.tokens = min(self.burst, self.tokens + (t - self.updated_at) * self.rate_per_s)
            self.updated_at = t
            if self.tokens < 1.0:
                return False
            self.tokens -= 1.0
            return True

def should_shed(inflight: int, recent_p95_ttft_ms: float | None) -> bool:
    return inflight >= CONFIG['max_inflight']

def now() -> float:
    return time.monotonic()
