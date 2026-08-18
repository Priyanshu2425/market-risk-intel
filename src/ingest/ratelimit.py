"""Per-domain token bucket (FR-102).

This is not politeness decoration. An unthrottled pass over the registry — two requests
per source across 40 sources — was enough for `sec.gov` to start answering
`403 Request Rate Threshold Exceeded` on *every* path, including its own privacy page,
and to keep doing so for minutes after the pass ended (docs/source-verification.md,
ADR-0004). Every request the fetcher makes goes through a bucket keyed by domain.

Three properties matter and each is tested:

* **Requests to one domain are spaced.** Default is FR-102's 1 request per 2 seconds.
* **Domains do not share a budget.** A slow regulator must not stall an unrelated feed.
* **A throttle signal makes the domain slower, not the request cleverer.** `penalise()`
  pushes the whole domain's next-available time forward. There is no path in this module
  that retries through a different route, a different agent, or a different host.

Burst capacity defaults to a single token, so the bucket never lets a cold start fire a
volley. When in doubt, slower.

Clock and sleep are injected, so the policy is tested rather than a mock of it.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from urllib.parse import urlsplit

# FR-102: "default 1 req/2s/domain, overridable per source".
DEFAULT_RATE_PER_SECOND = 0.5
DEFAULT_BURST_TOKENS = 1.0

# Hosts that have demonstrably punished this machine, or that publish a stricter rule than
# our default. Keyed by exact netloc because that is what `domain_of` returns.
PER_DOMAIN_RATE_OVERRIDES: dict[str, float] = {
    # SEC hard-blocked this machine host-wide during registry verification. Its own
    # published guidance is far more generous than this; we are not spending the credit.
    "www.sec.gov": 0.2,  # 1 request / 5s
    "sec.gov": 0.2,
    "efts.sec.gov": 0.2,
    # ECB regularly needs >20s to answer a single page. Asking faster helps nobody.
    "www.ecb.europa.eu": 0.25,  # 1 request / 4s
}

# Escalating per-domain cooldowns applied when a host says "slow down". Deliberately long:
# the next scheduled cycle picking the source up again is the correct recovery path, not a
# tight retry loop.
THROTTLE_PENALTY_SECONDS: tuple[float, ...] = (60.0, 300.0, 900.0)


def domain_of(url: str) -> str:
    """The rate-limiting key for a URL. Host and port, lowercased.

    Port is kept because a different port is a different service; scheme is dropped
    because http and https to one host are the same machine's patience.
    """
    netloc = urlsplit(url).netloc.lower()
    if not netloc:
        raise ValueError(f"cannot rate-limit a url with no host: {url!r}")
    return netloc


@dataclass
class TokenBucket:
    """One domain's budget.

    `acquire()` blocks until a token is available and returns how long it waited, which is
    what the tests assert on and what the crawl log reports.
    """

    rate_per_second: float = DEFAULT_RATE_PER_SECOND
    capacity: float = DEFAULT_BURST_TOKENS
    clock: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep

    _tokens: float = field(default=0.0, init=False)
    _last_refill: float | None = field(default=None, init=False)
    _blocked_until: float = field(default=0.0, init=False)
    _penalties: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        if self.rate_per_second <= 0:
            raise ValueError("rate_per_second must be positive")
        if self.capacity < 1:
            raise ValueError("capacity must allow at least one token")
        self._tokens = self.capacity

    def _refill(self) -> float:
        now = self.clock()
        if self._last_refill is None:
            self._last_refill = now
            return now
        elapsed = max(0.0, now - self._last_refill)
        self._last_refill = now
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate_per_second)
        return now

    def slow_to(self, rate_per_second: float) -> None:
        """Lower the rate. Never raises it — a host's `Crawl-delay` can only make us
        slower than the configured default, never faster than it."""
        if rate_per_second > 0 and rate_per_second < self.rate_per_second:
            self.rate_per_second = rate_per_second

    def penalise(self, seconds: float | None = None) -> float:
        """The host asked us to back off. Push its next-available time forward.

        Returns the cooldown applied. Successive penalties escalate, so a host that keeps
        refusing gets left alone for longer rather than probed harder.
        """
        if seconds is None:
            index = min(self._penalties, len(THROTTLE_PENALTY_SECONDS) - 1)
            seconds = THROTTLE_PENALTY_SECONDS[index]
        self._penalties += 1
        self._blocked_until = max(self._blocked_until, self.clock() + seconds)
        self._tokens = 0.0
        return seconds

    def acquire(self, tokens: float = 1.0) -> float:
        """Block until `tokens` are available. Returns seconds spent waiting."""
        waited = 0.0
        now = self._refill()

        cooldown = self._blocked_until - now
        if cooldown > 0:
            self.sleep(cooldown)
            waited += cooldown
            now = self._refill()

        if self._tokens < tokens:
            shortfall = (tokens - self._tokens) / self.rate_per_second
            self.sleep(shortfall)
            waited += shortfall
            self._refill()

        self._tokens = max(0.0, self._tokens - tokens)
        return waited


@dataclass
class DomainRateLimiter:
    """A token bucket per domain, created on first sight.

    Buckets are independent by construction: there is no global budget anywhere in this
    class, so a host in a 15-minute cooldown costs an unrelated host nothing.
    """

    default_rate_per_second: float = DEFAULT_RATE_PER_SECOND
    capacity: float = DEFAULT_BURST_TOKENS
    overrides: dict[str, float] = field(default_factory=lambda: dict(PER_DOMAIN_RATE_OVERRIDES))
    clock: Callable[[], float] = time.monotonic
    sleep: Callable[[float], None] = time.sleep
    _buckets: dict[str, TokenBucket] = field(default_factory=dict, repr=False)

    def bucket_for(self, url: str) -> TokenBucket:
        domain = domain_of(url)
        bucket = self._buckets.get(domain)
        if bucket is None:
            bucket = TokenBucket(
                rate_per_second=self.overrides.get(domain, self.default_rate_per_second),
                capacity=self.capacity,
                clock=self.clock,
                sleep=self.sleep,
            )
            self._buckets[domain] = bucket
        return bucket

    def acquire(self, url: str) -> float:
        return self.bucket_for(url).acquire()

    def penalise(self, url: str, seconds: float | None = None) -> float:
        return self.bucket_for(url).penalise(seconds)

    def note_crawl_delay(self, url: str, delay_seconds: float | None) -> None:
        """Honour a robots.txt `Crawl-delay` when it is stricter than our own rate."""
        if delay_seconds and delay_seconds > 0:
            self.bucket_for(url).slow_to(1.0 / delay_seconds)

    def rate_for(self, url: str) -> float:
        return self.bucket_for(url).rate_per_second
