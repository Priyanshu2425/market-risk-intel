"""robots.txt enforcement (FR-103).

The registry records a `robots_ok` verdict per source, but that verdict is a snapshot
taken by a human. This module is the live check the fetcher runs, cached 24h per host.

The failure semantics follow RFC 9309 and matter more than the parsing:

* 2xx  — obey what the file says.
* 4xx  — nothing was published, so nothing is forbidden. Fetch.
* else — the file exists but we could not read it. **Unknown is not permission.** Refuse
         everything on that host until it is readable again. Guessing "allowed" here is
         how a crawler ends up hammering a host that had already banned it.

Network is injected rather than imported, so the policy logic is tested for real.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol
from urllib.parse import urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

DEFAULT_TTL_SECONDS = 24 * 60 * 60

# Declared honestly, and never disguised as a browser: a host that blocks this agent has
# said no, and the answer to that is to drop the source, not to change the string. SEC
# EDGAR additionally asks for a contact address — set MRI_USER_AGENT to supply one.
USER_AGENT = os.environ.get(
    "MRI_USER_AGENT",
    "MarketRiskIntelBot/0.1 (+https://github.com/market-risk-intel; research crawler)",
)


@dataclass(frozen=True)
class RobotsFetch:
    """The outcome of asking a host for its robots.txt. `status = 0` means the request
    never completed — DNS failure, timeout, connection reset."""

    status: int
    text: str


class Fetcher(Protocol):
    def __call__(self, url: str) -> RobotsFetch: ...


def robots_url_for(url: str) -> str:
    """The robots.txt URL governing `url`. Raises on anything not http(s)."""
    parts = urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError(f"not an http(s) url: {url!r}")
    return urlunsplit((parts.scheme, parts.netloc, "/robots.txt", "", ""))


class RobotsPolicy:
    """One host's rules."""

    def __init__(self, parser: RobotFileParser | None, *, blanket: bool | None = None):
        self._parser = parser
        self._blanket = blanket  # True = allow all, False = deny all, None = ask parser

    @classmethod
    def parse(cls, text: str) -> RobotsPolicy:
        parser = RobotFileParser()
        parser.parse(text.splitlines())
        return cls(parser)

    @classmethod
    def from_fetch(cls, fetch: RobotsFetch) -> RobotsPolicy:
        if 200 <= fetch.status < 300:
            return cls.parse(fetch.text)
        if 400 <= fetch.status < 500:
            return cls(None, blanket=True)
        return cls(None, blanket=False)

    def allows(self, url: str, user_agent: str = USER_AGENT) -> bool:
        if self._blanket is not None:
            return self._blanket
        assert self._parser is not None
        return self._parser.can_fetch(user_agent, url)

    def crawl_delay_seconds(self, user_agent: str = USER_AGENT) -> float | None:
        if self._parser is None:
            return None
        delay = self._parser.crawl_delay(user_agent)
        return float(delay) if delay is not None else None


@dataclass
class RobotsCache:
    """Per-host robots.txt with a TTL, so a crawl of 40 sources is not 40 extra requests
    every cycle."""

    fetcher: Fetcher
    clock: Callable[[], float] = time.monotonic
    ttl_seconds: float = DEFAULT_TTL_SECONDS
    _entries: dict[str, tuple[RobotsPolicy, float]] = field(default_factory=dict, repr=False)

    def policy_for(self, url: str) -> RobotsPolicy:
        key = robots_url_for(url)
        now = self.clock()
        cached = self._entries.get(key)
        if cached is not None and now - cached[1] < self.ttl_seconds:
            return cached[0]
        policy = RobotsPolicy.from_fetch(self.fetcher(key))
        self._entries[key] = (policy, now)
        return policy

    def allows(self, url: str, user_agent: str = USER_AGENT) -> bool:
        return self.policy_for(url).allows(url, user_agent)
