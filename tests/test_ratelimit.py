"""Per-domain token bucket (FR-102).

The bucket exists because an unthrottled pass over this registry got this machine
hard-blocked by SEC, host-wide, for minutes. Two of these tests run against the real clock
so "it throttles" is measured rather than asserted about a mock; the rest inject clock and
sleep so a 15-minute cooldown can be tested in microseconds.
"""

from __future__ import annotations

import time

import pytest

from src.ingest.ratelimit import (
    DEFAULT_RATE_PER_SECOND,
    THROTTLE_PENALTY_SECONDS,
    DomainRateLimiter,
    TokenBucket,
    domain_of,
)


class Recorder:
    """A sleep that records instead of sleeping, paired with a clock it advances."""

    def __init__(self) -> None:
        self.slept: list[float] = []
        self.now = 0.0

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds

    def clock(self) -> float:
        return self.now

    @property
    def total(self) -> float:
        return sum(self.slept)


def limiter(recorder: Recorder, **kwargs) -> DomainRateLimiter:
    kwargs.setdefault("overrides", {})
    return DomainRateLimiter(clock=recorder.clock, sleep=recorder.sleep, **kwargs)


# ── it actually throttles, against the real clock ─────────────────────────────


def test_repeated_requests_to_one_domain_take_at_least_the_expected_time():
    # 20 req/s so the assertion is real without making the suite slow. Four requests
    # spend one token immediately and then wait 0.05s each: at least 0.15s of wall clock.
    bucket_rate = 20.0
    limits = DomainRateLimiter(default_rate_per_second=bucket_rate, overrides={})

    start = time.monotonic()
    for _ in range(4):
        limits.acquire("https://example.org/page")
    elapsed = time.monotonic() - start

    assert elapsed >= 3 / bucket_rate


def test_different_domains_do_not_share_a_budget():
    # The same four requests spread across four hosts pay nothing, because each host has
    # its own bucket. A slow regulator must never stall an unrelated feed.
    limits = DomainRateLimiter(default_rate_per_second=20.0, overrides={})

    start = time.monotonic()
    for host in ("a.example", "b.example", "c.example", "d.example"):
        limits.acquire(f"https://{host}/page")
    elapsed = time.monotonic() - start

    assert elapsed < 1 / 20.0


# ── spacing ───────────────────────────────────────────────────────────────────


def test_the_first_request_to_a_domain_is_not_delayed():
    recorder = Recorder()

    waited = limiter(recorder).acquire("https://example.org/a")

    assert waited == 0.0
    assert recorder.slept == []


def test_the_default_rate_is_one_request_every_two_seconds():
    # FR-102's stated default. Changing it is a decision, not a tuning knob.
    recorder = Recorder()
    limits = limiter(recorder)

    limits.acquire("https://example.org/a")
    second = limits.acquire("https://example.org/b")
    third = limits.acquire("https://example.org/c")

    assert DEFAULT_RATE_PER_SECOND == 0.5
    assert second == pytest.approx(2.0)
    assert third == pytest.approx(2.0)


def test_a_domain_override_makes_that_domain_slower_and_leaves_others_alone():
    recorder = Recorder()
    limits = DomainRateLimiter(
        clock=recorder.clock, sleep=recorder.sleep, overrides={"www.sec.gov": 0.2}
    )

    limits.acquire("https://www.sec.gov/a")
    sec = limits.acquire("https://www.sec.gov/b")
    limits.acquire("https://www.rbi.org.in/a")
    rbi = limits.acquire("https://www.rbi.org.in/b")

    assert sec == pytest.approx(5.0)
    assert rbi == pytest.approx(2.0)


def test_sec_ships_a_slower_default_than_everyone_else():
    # Not decoration: sec.gov is the host that actually blocked this machine.
    limits = DomainRateLimiter()

    assert limits.rate_for("https://www.sec.gov/x") < limits.rate_for("https://www.rbi.org.in/x")


# ── robots.txt Crawl-delay ────────────────────────────────────────────────────


def test_a_stricter_crawl_delay_slows_the_bucket():
    recorder = Recorder()
    limits = limiter(recorder)

    limits.note_crawl_delay("https://example.org/a", 10.0)
    limits.acquire("https://example.org/a")
    waited = limits.acquire("https://example.org/b")

    assert waited == pytest.approx(10.0)


def test_a_generous_crawl_delay_never_speeds_us_up():
    # A host saying "one request per second is fine" does not license us to take it.
    recorder = Recorder()
    limits = limiter(recorder)

    limits.note_crawl_delay("https://example.org/a", 0.1)

    assert limits.rate_for("https://example.org/a") == DEFAULT_RATE_PER_SECOND


# ── throttle signals ──────────────────────────────────────────────────────────


def test_a_throttle_signal_pushes_the_whole_domain_into_a_cooldown():
    recorder = Recorder()
    limits = limiter(recorder)

    applied = limits.penalise("https://example.org/a")
    waited = limits.acquire("https://example.org/b")

    assert applied == THROTTLE_PENALTY_SECONDS[0]
    assert waited >= THROTTLE_PENALTY_SECONDS[0]


def test_repeated_throttling_backs_off_further_each_time():
    recorder = Recorder()
    limits = limiter(recorder)

    applied = [limits.penalise("https://example.org/a") for _ in range(4)]

    assert applied == [
        THROTTLE_PENALTY_SECONDS[0],
        THROTTLE_PENALTY_SECONDS[1],
        THROTTLE_PENALTY_SECONDS[2],
        THROTTLE_PENALTY_SECONDS[2],
    ]


def test_a_host_naming_a_longer_cooldown_gets_it():
    recorder = Recorder()
    limits = limiter(recorder)

    assert limits.penalise("https://example.org/a", 900.0) == 900.0


def test_one_domains_cooldown_costs_another_domain_nothing():
    recorder = Recorder()
    limits = limiter(recorder)

    limits.penalise("https://blocked.example/a")
    waited = limits.acquire("https://other.example/a")

    assert waited == 0.0


# ── keys and guards ───────────────────────────────────────────────────────────


def test_the_bucket_key_is_the_host_and_is_case_insensitive():
    assert domain_of("https://WWW.SEC.GOV/cgi-bin/browse") == "www.sec.gov"
    assert domain_of("http://example.org:8080/x") == "example.org:8080"


def test_a_url_with_no_host_cannot_be_rate_limited():
    with pytest.raises(ValueError):
        domain_of("/relative/path")


@pytest.mark.parametrize("kwargs", [{"rate_per_second": 0.0}, {"capacity": 0.5}])
def test_a_bucket_that_could_never_throttle_is_refused(kwargs):
    with pytest.raises(ValueError):
        TokenBucket(**kwargs)
