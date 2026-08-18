"""The registry's compliance columns are human-entered, so something has to check them
against the live site. These tests cover that comparison; the network is injected."""

from __future__ import annotations

from src.ingest.registry import Source
from src.ingest.robots import RobotsCache, RobotsFetch
from src.ingest.verify_sources import Verdict, check_source

ALLOW_ALL = "User-agent: *\nDisallow: /admin/\n"
DENY_ALL = "User-agent: *\nDisallow: /\n"


def source(**overrides) -> Source:
    row = {
        "id": "rbi-press-releases",
        "name": "RBI Press Releases",
        "url": "https://www.rbi.org.in/pressreleases_rss.xml",
        "kind": "rss",
        "category": "central_bank",
        "region": ["IN"],
        "cadence_minutes": 30,
        "trust_weight": 1.0,
        "robots_ok": True,
        "tos_url": "https://www.rbi.org.in/Scripts/Disclaimer.aspx",
    }
    row.update(overrides)
    return Source(**row)


def robots(text: str, status: int = 200) -> RobotsCache:
    return RobotsCache(fetcher=lambda url: RobotsFetch(status=status, text=text), clock=lambda: 0.0)


def head(status: int, body: str = "<rss><channel><item/></channel></rss>"):
    return lambda url: (status, body)


def test_reachable_and_permitted_source_passes():
    verdict = check_source(source(), fetch=head(200), robots_cache=robots(ALLOW_ALL))

    assert verdict.ok is True
    assert verdict.problems == []


def test_source_recorded_as_allowed_but_actually_disallowed_fails_loudly():
    verdict = check_source(source(robots_ok=True), fetch=head(200), robots_cache=robots(DENY_ALL))

    assert verdict.ok is False
    assert any("robots" in p for p in verdict.problems)
    assert verdict.robots_allows is False


def test_dead_url_is_reported():
    verdict = check_source(source(), fetch=head(404), robots_cache=robots(ALLOW_ALL))

    assert verdict.ok is False
    assert any("404" in p for p in verdict.problems)


def test_rss_source_serving_no_items_is_reported():
    # A feed that parses but carries nothing is a registry row that will silently
    # contribute zero documents forever.
    verdict = check_source(
        source(), fetch=head(200, "<rss><channel></channel></rss>"), robots_cache=robots(ALLOW_ALL)
    )

    assert verdict.ok is False
    assert any("item" in p for p in verdict.problems)


def test_dead_tos_link_is_reported():
    # A ToS column pointing at a 404 is a compliance claim nobody can check. It is
    # recorded per row precisely so it stays checkable.
    def fetch(url):
        return (404, "") if "Disclaimer" in url else (200, "<rss><item/></rss>")

    verdict = check_source(source(), fetch=fetch, robots_cache=robots(ALLOW_ALL))

    assert verdict.ok is False
    assert any("tos_url" in p for p in verdict.problems)


def test_disabled_source_is_skipped_without_touching_the_network():
    calls: list[str] = []

    def fetch(url):
        calls.append(url)
        return (200, "")

    verdict = check_source(
        source(robots_ok=False, enabled=False), fetch=fetch, robots_cache=robots(DENY_ALL)
    )

    assert verdict.skipped is True
    assert calls == []


def test_verdict_renders_a_one_line_summary():
    verdict = Verdict(source_id="x", ok=False, status=500, robots_allows=True, problems=["boom"])

    assert "x" in verdict.line() and "boom" in verdict.line()
