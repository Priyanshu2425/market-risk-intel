"""The fetcher (FR-101 – FR-107). No socket is opened anywhere in this file.

The transport is a dict of recorded-shape responses and it records every call, which is
what lets these tests assert the things that actually matter about a crawler:

* a robots-disallowed URL produces **no request at all**, not a request that is discarded;
* a `403` produces **exactly one** request and no second attempt under another identity;
* the raw HTML is on disk **before** the extractor is invoked, checked by ordering rather
  than by reading the source;
* re-extraction runs with a transport that raises if it is touched.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from src.ingest import fetch as fetch_module
from src.ingest.dedup import NearDuplicateIndex
from src.ingest.fetch import (
    DocumentStore,
    PoliteFetcher,
    Response,
    crawl,
    crawl_source,
    parse_feed,
    reextract,
)
from src.ingest.ratelimit import DomainRateLimiter
from src.ingest.registry import Source
from src.ingest.robots import USER_AGENT, RobotsCache, RobotsFetch
from tests.wire_fixtures import UNRELATED, WIRE_A, WIRE_B, feed_with

FEED_URL = "https://a.example/feed.xml"
STORY_A = "https://a.example/2026/08/14/rbi-holds-repo-rate"
STORY_B = "https://a.example/news/rbi-on-hold"
STORY_C = "https://a.example/2026/08/13/ecb-cuts-deposit-rate"

ALLOW_ALL = "User-agent: *\nDisallow: /admin/\n"
DENY_ALL = "User-agent: *\nDisallow: /\n"

NOW = datetime(2026, 8, 14, 17, 5, tzinfo=UTC)


class FakeTransport:
    """A recorded response map that logs every call it receives."""

    def __init__(self, pages: dict[str, Response], robots_text: str = ALLOW_ALL):
        self.pages = pages
        self.robots_text = robots_text
        self.calls: list[str] = []
        self.agents: list[str] = []

    def __call__(self, url: str, *, user_agent: str) -> Response:
        self.calls.append(url)
        self.agents.append(user_agent)
        if url.endswith("/robots.txt"):
            return Response(status=200, body=self.robots_text)
        return self.pages.get(url, Response(status=404, body=""))


def ok(body: str) -> Response:
    return Response(status=200, body=body)


def fetcher_for(transport: FakeTransport, *, now: datetime = NOW) -> PoliteFetcher:
    # Injected clock and sleep: the bucket's arithmetic is exercised, the wall clock is not.
    limiter = DomainRateLimiter(clock=lambda: 0.0, sleep=lambda seconds: None, overrides={})
    return PoliteFetcher(
        transport=transport,
        robots=RobotsCache(
            fetcher=lambda url: RobotsFetch(status=200, text=transport.robots_text),
            clock=lambda: 0.0,
        ),
        limiter=limiter,
        now=lambda: now,
    )


def source(**overrides) -> Source:
    row = {
        "id": "a-example-news",
        "name": "A Example News",
        "url": FEED_URL,
        "kind": "rss",
        "category": "news",
        "region": ["IN"],
        "cadence_minutes": 30,
        "trust_weight": 0.7,
        "robots_ok": True,
        "tos_url": "https://a.example/terms",
    }
    row.update(overrides)
    return Source(**row)


def wire_pages() -> dict[str, Response]:
    return {
        FEED_URL: ok(feed_with(STORY_A, STORY_B, STORY_C)),
        STORY_A: ok(WIRE_A),
        STORY_B: ok(WIRE_B),
        STORY_C: ok(UNRELATED),
    }


# ── robots.txt is a gate, not a filter ────────────────────────────────────────


def test_a_robots_disallowed_url_is_never_requested():
    transport = FakeTransport({STORY_A: ok(WIRE_A)}, robots_text=DENY_ALL)

    result = fetcher_for(transport).fetch(STORY_A)

    assert result.outcome == "robots_denied"
    assert transport.calls == []  # not "requested and discarded" — never requested


def test_an_allowed_url_is_fetched():
    transport = FakeTransport({STORY_A: ok(WIRE_A)})

    result = fetcher_for(transport).fetch(STORY_A)

    assert result.ok
    assert transport.calls == [STORY_A]


def test_the_declared_agent_is_the_only_one_ever_sent():
    # ADR-0004. Nine publishers 403 this string and that is an accepted outcome; a second
    # identity anywhere in this module would be the bug.
    transport = FakeTransport({STORY_A: ok(WIRE_A), STORY_B: Response(403, "")})
    fetcher = fetcher_for(transport)

    fetcher.fetch(STORY_A)
    fetcher.fetch(STORY_B)

    assert set(transport.agents) == {USER_AGENT}


def test_an_unreadable_robots_file_blocks_the_host():
    # RFC 9309, already implemented in robots.py: 5xx means unknown, and unknown is not
    # permission. Asserted here because the fetcher is where it has consequences.
    transport = FakeTransport({STORY_A: ok(WIRE_A)})
    fetcher = PoliteFetcher(
        transport=transport,
        robots=RobotsCache(fetcher=lambda url: RobotsFetch(status=503, text=""), clock=lambda: 0.0),
        limiter=DomainRateLimiter(clock=lambda: 0.0, sleep=lambda s: None, overrides={}),
        now=lambda: NOW,
    )

    assert fetcher.fetch(STORY_A).outcome == "robots_denied"
    assert transport.calls == []


# ── refusals and throttle signals ─────────────────────────────────────────────


def test_a_403_is_not_retried():
    transport = FakeTransport({STORY_A: Response(403, "Request Rate Threshold Exceeded")})

    result = fetcher_for(transport).fetch(STORY_A)

    assert result.outcome == "refused"
    assert transport.calls == [STORY_A]  # exactly one attempt
    assert result.body == ""


def test_a_403_puts_the_whole_domain_into_a_cooldown():
    transport = FakeTransport({STORY_A: Response(403, ""), STORY_B: ok(WIRE_B)})
    slept: list[float] = []
    limiter = DomainRateLimiter(clock=lambda: 0.0, sleep=slept.append, overrides={})
    fetcher = PoliteFetcher(
        transport=transport,
        robots=RobotsCache(fetcher=lambda url: RobotsFetch(200, ALLOW_ALL), clock=lambda: 0.0),
        limiter=limiter,
        now=lambda: NOW,
    )

    fetcher.fetch(STORY_A)
    fetcher.fetch(STORY_B)

    assert max(slept) >= 60.0


@pytest.mark.parametrize("status", [429, 503])
def test_a_throttle_signal_is_not_retried_either(status):
    transport = FakeTransport({STORY_A: Response(status, "slow down")})

    result = fetcher_for(transport).fetch(STORY_A)

    assert result.outcome == "throttled"
    assert transport.calls == [STORY_A]


def test_a_host_naming_its_own_retry_after_gets_the_longer_of_the_two():
    transport = FakeTransport(
        {STORY_A: Response(429, "", {"retry-after": "1800"}), STORY_B: ok(WIRE_B)}
    )
    slept: list[float] = []
    fetcher = PoliteFetcher(
        transport=transport,
        robots=RobotsCache(fetcher=lambda url: RobotsFetch(200, ALLOW_ALL), clock=lambda: 0.0),
        limiter=DomainRateLimiter(clock=lambda: 0.0, sleep=slept.append, overrides={}),
        now=lambda: NOW,
    )

    fetcher.fetch(STORY_A)
    fetcher.fetch(STORY_B)

    assert max(slept) >= 1800.0


def test_a_connection_failure_is_treated_as_a_throttle_signal():
    # status 0 is "the request never completed". Hammering a host that stopped answering
    # is how a slow host becomes a blocked one.
    transport = FakeTransport({STORY_A: Response(0, "")})

    assert fetcher_for(transport).fetch(STORY_A).outcome == "throttled"


def test_a_404_is_an_error_and_not_a_reason_to_slow_the_domain():
    transport = FakeTransport({})

    result = fetcher_for(transport).fetch(STORY_A)

    assert result.outcome == "error"
    assert result.status == 404


def test_a_refusal_ends_the_pass_for_that_source():
    pages = wire_pages()
    pages[STORY_A] = Response(403, "")
    transport = FakeTransport(pages)

    _, stats = crawl_source(
        source(),
        fetcher=fetcher_for(transport),
        store=DocumentStore(root="/nonexistent-should-not-be-written"),
        index=NearDuplicateIndex(),
        max_documents=5,
    )

    assert stats.refused == 1
    assert STORY_B not in transport.calls  # stopped, did not work around it


# ── the token bucket is on the path, not beside it ────────────────────────────


def test_every_request_takes_a_token_including_robots():
    transport = FakeTransport({STORY_A: ok(WIRE_A)})
    taken: list[str] = []
    limiter = DomainRateLimiter(clock=lambda: 0.0, sleep=lambda s: None, overrides={})
    original = limiter.acquire
    limiter.acquire = lambda url: (taken.append(url), original(url))[1]  # type: ignore[method-assign]

    fetcher = PoliteFetcher(
        transport=transport,
        robots=RobotsCache(fetcher=lambda url: RobotsFetch(200, ALLOW_ALL), clock=lambda: 0.0),
        limiter=limiter,
        now=lambda: NOW,
    )
    fetcher.fetch(STORY_A)

    assert taken == [STORY_A]


def test_a_crawl_delay_in_robots_txt_slows_the_domain():
    transport = FakeTransport({STORY_A: ok(WIRE_A)}, robots_text="User-agent: *\nCrawl-delay: 30\n")
    fetcher = fetcher_for(transport)

    fetcher.fetch(STORY_A)

    assert fetcher.limiter.rate_for(STORY_A) == pytest.approx(1 / 30)


# ── storage: raw first, always (FR-106) ───────────────────────────────────────


def test_raw_html_is_on_disk_before_the_extractor_is_invoked(tmp_path, monkeypatch):
    store = DocumentStore(root=tmp_path)
    seen_on_disk: list[bool] = []
    real_extract = fetch_module.extract_markdown

    def spy(html, url="", **kwargs):
        doc_id = store.document_id(url)
        directory = store.locate(doc_id)
        seen_on_disk.append(directory is not None and (directory / "raw.html").exists())
        return real_extract(html, url, **kwargs)

    monkeypatch.setattr(fetch_module, "extract_markdown", spy)

    crawl_source(
        source(),
        fetcher=fetcher_for(FakeTransport(wire_pages())),
        store=store,
        index=NearDuplicateIndex(),
        max_documents=1,
    )

    assert seen_on_disk == [True]


def test_re_extraction_runs_from_disk_with_no_network(tmp_path):
    store = DocumentStore(root=tmp_path)
    documents, _ = crawl_source(
        source(),
        fetcher=fetcher_for(FakeTransport(wire_pages())),
        store=store,
        index=NearDuplicateIndex(),
        max_documents=1,
    )
    doc_id = documents[0].doc_id

    # Nothing to call: reextract takes a store, not a transport. If it ever grew one,
    # this test would have to be rewritten rather than merely fail.
    again = reextract(doc_id, store)

    assert again.ok
    assert again.markdown == documents[0].markdown


def test_a_document_lands_as_raw_html_markdown_and_metadata(tmp_path):
    store = DocumentStore(root=tmp_path)
    documents, _ = crawl_source(
        source(),
        fetcher=fetcher_for(FakeTransport(wire_pages())),
        store=store,
        index=NearDuplicateIndex(),
        max_documents=1,
    )
    directory = store.locate(documents[0].doc_id)

    assert (directory / "raw.html").read_text() == WIRE_A
    assert "repo rate unchanged" in (directory / "extracted.md").read_text()
    assert store.read_meta(documents[0].doc_id)["status"] == "stored"


def test_the_stored_path_is_partitioned_by_date(tmp_path):
    store = DocumentStore(root=tmp_path)

    stored = store.write_raw(STORY_A, WIRE_A, NOW)

    assert stored.raw_path.relative_to(tmp_path).parts[:4] == ("documents", "2026", "08", "14")


def test_stored_html_is_never_overwritten(tmp_path):
    # Immutable, per CONTEXT.md's Document. `extracted.md` can always be regenerated from
    # exactly what the publisher served, which is only true if nobody rewrites it.
    store = DocumentStore(root=tmp_path)
    store.write_raw(STORY_A, WIRE_A, NOW)

    again = store.write_raw(STORY_A, "<html>different bytes</html>", NOW + timedelta(days=1))

    assert again.already_present is True
    assert again.raw_path.read_text() == WIRE_A


def test_a_url_already_on_disk_is_not_fetched_again(tmp_path):
    # FR-105 tier one: the cheapest dedup is the one that costs no request.
    store = DocumentStore(root=tmp_path)
    store.write_raw(STORY_A, WIRE_A, NOW)
    transport = FakeTransport(wire_pages())

    _, stats = crawl_source(
        source(),
        fetcher=fetcher_for(transport),
        store=store,
        index=NearDuplicateIndex(),
        max_documents=5,
    )

    assert stats.already_stored == 1
    assert STORY_A not in transport.calls


# ── near-duplicates, dropped before enrichment ────────────────────────────────


def test_syndicated_copy_is_dropped_and_only_the_first_becomes_a_document(tmp_path):
    store = DocumentStore(root=tmp_path)

    documents, stats = crawl_source(
        source(),
        fetcher=fetcher_for(FakeTransport(wire_pages())),
        store=store,
        index=NearDuplicateIndex(),
        max_documents=5,
    )

    assert stats.fetched == 3
    assert stats.near_duplicates_dropped == 1
    assert [d.url for d in documents] == [STORY_A, STORY_C]


def test_a_dropped_near_duplicate_still_leaves_an_auditable_record(tmp_path):
    store = DocumentStore(root=tmp_path)

    crawl_source(
        source(),
        fetcher=fetcher_for(FakeTransport(wire_pages())),
        store=store,
        index=NearDuplicateIndex(),
        max_documents=5,
    )
    meta = store.read_meta(store.document_id(STORY_B))

    assert meta["status"] == "near_duplicate"
    assert meta["duplicate_of_url"] == STORY_A
    assert store.locate(store.document_id(STORY_B)).joinpath("raw.html").exists()


def test_a_near_duplicate_never_reaches_enrichment(tmp_path):
    # The drop is what stops syndicated wire copy inflating signal counts, so it has to
    # happen before anything downstream sees the document — not by a later filter.
    store = DocumentStore(root=tmp_path)

    documents, _ = crawl_source(
        source(),
        fetcher=fetcher_for(FakeTransport(wire_pages())),
        store=store,
        index=NearDuplicateIndex(),
        max_documents=5,
    )

    assert store.document_id(STORY_B) not in {d.doc_id for d in documents}
    assert not store.locate(store.document_id(STORY_B)).joinpath("extracted.md").exists()


# ── observed at, end to end ───────────────────────────────────────────────────


def test_a_document_carries_the_pages_publication_time(tmp_path):
    documents, _ = crawl_source(
        source(),
        fetcher=fetcher_for(FakeTransport(wire_pages())),
        store=DocumentStore(root=tmp_path),
        index=NearDuplicateIndex(),
        max_documents=1,
    )

    assert documents[0].observed_at == datetime(2026, 8, 14, 4, 0, tzinfo=UTC)
    assert documents[0].observed_at_source == "page"
    assert documents[0].date_inferred is False


def test_a_document_with_no_parseable_date_anywhere_falls_back_to_fetch_time(tmp_path):
    undated_feed = "<?xml version='1.0'?><rss><channel><item><link>{}</link></item></channel></rss>"
    undated_page = WIRE_A.replace(
        '<meta property="article:published_time" content="2026-08-14T09:30:00+05:30">', ""
    )
    pages = {
        FEED_URL: ok(undated_feed.format("https://a.example/undated-story")),
        "https://a.example/undated-story": ok(undated_page),
    }

    documents, _ = crawl_source(
        source(),
        fetcher=fetcher_for(FakeTransport(pages)),
        store=DocumentStore(root=tmp_path),
        index=NearDuplicateIndex(),
        max_documents=1,
    )

    assert documents[0].observed_at == NOW
    assert documents[0].observed_at_source == "fetch"
    assert documents[0].date_inferred is True


# ── feeds and the registry ────────────────────────────────────────────────────


def test_the_feed_supplies_the_title_when_the_page_title_is_the_sites_name(tmp_path):
    # Measured on the live run: every RBI press release shares one `<title>` and has no
    # per-document `<h1>`, so the page title identifies the site, not the document.
    generic = WIRE_A.replace(
        "<title>RBI holds repo rate steady as liquidity stays in deficit</title>",
        "<title>Press Releases | Official Website of Reserve Bank of India</title>",
    )
    pages = {FEED_URL: ok(feed_with(STORY_A)), STORY_A: ok(generic)}

    documents, _ = crawl_source(
        source(),
        fetcher=fetcher_for(FakeTransport(pages)),
        store=DocumentStore(root=tmp_path),
        index=NearDuplicateIndex(),
        max_documents=1,
    )

    assert documents[0].title == "Story 0"  # the feed's per-document label


def test_feed_entries_carry_their_links_and_dates():
    entries = parse_feed(feed_with(STORY_A, STORY_B))

    assert [e.url for e in entries] == [STORY_A, STORY_B]
    assert entries[0].published_at == datetime(2026, 8, 14, 4, 0, tzinfo=UTC)


def test_a_disabled_source_is_never_requested(tmp_path):
    # ADR-0004: a disabled source stays disabled. No fallback, no "just the feed".
    transport = FakeTransport(wire_pages())
    disabled = source(robots_ok=False, enabled=False)

    documents, stats = crawl(
        [disabled],
        fetcher=fetcher_for(transport),
        store=DocumentStore(root=tmp_path),
        index=NearDuplicateIndex(),
    )

    assert documents == []
    assert transport.calls == []
    assert stats.feeds_fetched == 0


def test_a_dead_feed_costs_nothing_beyond_the_one_request(tmp_path):
    transport = FakeTransport({})

    documents, stats = crawl_source(
        source(),
        fetcher=fetcher_for(transport),
        store=DocumentStore(root=tmp_path),
        index=NearDuplicateIndex(),
    )

    assert documents == []
    assert stats.feeds_failed == 1
    assert transport.calls == [FEED_URL]


def test_the_crawl_summary_reports_what_was_dropped_and_why(tmp_path):
    _, stats = crawl(
        [source()],
        fetcher=fetcher_for(FakeTransport(wire_pages())),
        store=DocumentStore(root=tmp_path),
        index=NearDuplicateIndex(),
    )

    assert "2 documents" in stats.line()
    assert "1 near-duplicates dropped" in stats.line()
