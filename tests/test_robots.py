"""robots.txt enforcement (FR-103). Network is injected, so these are real tests of the
policy logic rather than tests of a mock."""

from __future__ import annotations

import pytest

from src.ingest.robots import RobotsCache, RobotsFetch, RobotsPolicy, robots_url_for

UA = "MarketRiskIntelBot"

SIMPLE = """
User-agent: *
Disallow: /private/
Disallow: /search
"""


def test_robots_url_is_derived_from_any_page_on_the_host():
    assert robots_url_for("https://www.rbi.org.in/Scripts/BS_PressRelease.aspx?prid=1") == (
        "https://www.rbi.org.in/robots.txt"
    )


def test_disallowed_path_is_blocked():
    policy = RobotsPolicy.parse(SIMPLE)

    assert policy.allows("https://example.org/private/report.html", UA) is False


def test_unlisted_path_is_allowed():
    policy = RobotsPolicy.parse(SIMPLE)

    assert policy.allows("https://example.org/press/2026/note.html", UA) is True


def test_agent_specific_group_overrides_the_wildcard_group():
    text = """
User-agent: *
Disallow: /

User-agent: MarketRiskIntelBot
Disallow: /private/
"""
    policy = RobotsPolicy.parse(text)

    assert policy.allows("https://example.org/press/note.html", UA) is True
    assert policy.allows("https://example.org/private/note.html", UA) is False


def test_missing_robots_file_allows_everything():
    # RFC 9309: 404 means no restrictions were published.
    policy = RobotsPolicy.from_fetch(RobotsFetch(status=404, text=""))

    assert policy.allows("https://example.org/anything", UA) is True


def test_unreachable_robots_file_blocks_everything():
    # RFC 9309 again: a 5xx means "unknown", and unknown is not permission. Guessing
    # allowed here is how a crawler ends up hammering a host that had banned it.
    policy = RobotsPolicy.from_fetch(RobotsFetch(status=503, text=""))

    assert policy.allows("https://example.org/anything", UA) is False


def test_crawl_delay_is_read_for_the_matching_agent():
    policy = RobotsPolicy.parse("User-agent: *\nCrawl-delay: 10\n")

    assert policy.crawl_delay_seconds(UA) == 10.0


class CountingFetcher:
    def __init__(self, text: str = SIMPLE):
        self.text = text
        self.calls: list[str] = []

    def __call__(self, url: str) -> RobotsFetch:
        self.calls.append(url)
        return RobotsFetch(status=200, text=self.text)


def test_robots_file_is_fetched_once_per_host_within_the_ttl():
    fetcher = CountingFetcher()
    clock = iter([0.0, 60.0, 60.0])
    cache = RobotsCache(fetcher=fetcher, clock=lambda: next(clock), ttl_seconds=86_400)

    assert cache.allows("https://example.org/a", UA) is True
    assert cache.allows("https://example.org/b", UA) is True
    assert fetcher.calls == ["https://example.org/robots.txt"]


def test_robots_file_is_refetched_after_the_ttl_expires():
    fetcher = CountingFetcher()
    clock = iter([0.0, 90_000.0, 90_000.0])
    cache = RobotsCache(fetcher=fetcher, clock=lambda: next(clock), ttl_seconds=86_400)

    cache.allows("https://example.org/a", UA)
    cache.allows("https://example.org/b", UA)

    assert len(fetcher.calls) == 2


def test_each_host_gets_its_own_robots_file():
    fetcher = CountingFetcher()
    cache = RobotsCache(fetcher=fetcher, clock=lambda: 0.0)

    cache.allows("https://a.example/x", UA)
    cache.allows("https://b.example/x", UA)

    assert fetcher.calls == ["https://a.example/robots.txt", "https://b.example/robots.txt"]


@pytest.mark.parametrize("url", ["", "not-a-url", "ftp://example.org/x"])
def test_non_http_urls_are_refused_rather_than_guessed(url):
    with pytest.raises(ValueError):
        robots_url_for(url)
