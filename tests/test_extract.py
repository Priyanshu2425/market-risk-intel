"""Extraction and **observed at** (FR-104, FR-107).

The half of this file that matters most is the bottom half. **Observed at** is the time
axis of every aggregate and it *falls back* — publication time where parseable, else fetch
time — so both directions are tested, and so is the case the data plan calls out
explicitly: a backfilled 2024 document must carry its 2024 publication time, not the
afternoon it was loaded.

No network. Every input here is a string.
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from src.ingest.extract import (
    MIN_WORD_COUNT,
    extract_markdown,
    parse_datetime,
    parse_published_at,
    resolve_observed_at,
)
from tests.wire_fixtures import WIRE_A

FETCHED_AT = datetime(2026, 8, 14, 17, 5, tzinfo=UTC)
PUBLISHED_AT = datetime(2026, 8, 14, 4, 0, tzinfo=UTC)


# ── markdown ──────────────────────────────────────────────────────────────────


def test_a_real_page_extracts_to_markdown_without_its_chrome():
    extraction = extract_markdown(WIRE_A, "https://a.example/2026/08/14/rbi-holds")

    assert extraction.ok
    assert extraction.word_count > MIN_WORD_COUNT
    assert "repo rate unchanged at 6.50 percent" in extraction.markdown
    assert "Subscribe" not in extraction.markdown
    assert "Privacy" not in extraction.markdown


def test_the_headline_survives_extraction():
    extraction = extract_markdown(WIRE_A, "https://a.example/x")

    assert "RBI holds repo rate steady" in extraction.title


def test_a_page_below_the_word_floor_is_a_failure_not_a_short_document():
    # FR-104. Almost always a consent wall or a paywall interstitial, and not worth an
    # enrichment call either way.
    html = "<html><body><article><p>Please accept cookies to continue reading.</p></article></body></html>"

    extraction = extract_markdown(html, "https://a.example/x")

    assert extraction.ok is False
    assert "word" in extraction.reason


def test_empty_html_fails_rather_than_raising():
    assert extract_markdown("", "https://a.example/x").ok is False


def test_unparseable_markup_fails_rather_than_ending_the_crawl():
    extraction = extract_markdown("<<<>>> not really html", "https://a.example/x")

    assert extraction.ok is False


# ── FR-107's date chain ───────────────────────────────────────────────────────


JSON_LD = """<html><head>
<script type="application/ld+json">
{"@context":"https://schema.org","@type":"NewsArticle","datePublished":"2026-08-14T04:00:00Z"}
</script>
<meta property="article:published_time" content="2020-01-01T00:00:00Z">
<time datetime="2019-01-01T00:00:00Z">old</time>
</head><body></body></html>"""


def test_json_ld_wins_the_chain():
    found, source = parse_published_at(JSON_LD, "https://a.example/2018/01/01/x")

    assert found == PUBLISHED_AT
    assert source == "json-ld"


def test_opengraph_is_used_when_there_is_no_json_ld():
    html = '<meta property="article:published_time" content="2026-08-14T04:00:00Z">'

    found, source = parse_published_at(html, "")

    assert found == PUBLISHED_AT
    assert source == "opengraph"


def test_a_time_element_is_used_when_there_is_no_metadata():
    html = "<article><time datetime='2026-08-14T04:00:00Z'>14 August</time></article>"

    found, source = parse_published_at(html, "")

    assert found == PUBLISHED_AT
    assert source == "time-element"


def test_the_url_slug_is_the_last_resort():
    found, source = parse_published_at("<html></html>", "https://a.example/2026/08/14/rbi-holds")

    assert found == datetime(2026, 8, 14, tzinfo=UTC)
    assert source == "url-slug"


def test_a_month_level_slug_is_not_rounded_to_the_first():
    # A document dated to the first of its month is a fabricated timestamp, and a
    # fabricated timestamp is worse than an absent one because only the absent one is
    # flagged.
    found, source = parse_published_at("<html></html>", "https://a.example/2026/08/rbi-holds")

    assert found is None
    assert source is None


def test_a_page_with_nothing_datable_yields_nothing():
    assert parse_published_at("<html><body>hi</body></html>", "https://a.example/x") == (None, None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2026-08-14T04:00:00Z", PUBLISHED_AT),
        ("2026-08-14T09:30:00+05:30", PUBLISHED_AT),
        ("Fri, 14 Aug 2026 04:00:00 GMT", PUBLISHED_AT),
        ("2026-08-14", datetime(2026, 8, 14, tzinfo=UTC)),
        ("2026-08-14T04:00:00", PUBLISHED_AT),  # naive is read as UTC, not as local time
    ],
)
def test_the_date_formats_publishers_actually_emit(raw, expected):
    assert parse_datetime(raw) == expected


@pytest.mark.parametrize("raw", [None, "", "  ", "sometime last week", "14th of never"])
def test_an_undatable_string_returns_none_rather_than_a_guess(raw):
    assert parse_datetime(raw) is None


# ── observed at, both directions ──────────────────────────────────────────────


def test_observed_at_uses_the_publication_time_when_the_page_carries_one():
    observed = resolve_observed_at(
        page_published_at=PUBLISHED_AT, feed_published_at=None, fetched_at=FETCHED_AT
    )

    assert observed.value == PUBLISHED_AT
    assert observed.source == "page"
    assert observed.date_inferred is False


def test_observed_at_falls_back_to_fetch_time_when_nothing_is_parseable():
    observed = resolve_observed_at(
        page_published_at=None, feed_published_at=None, fetched_at=FETCHED_AT
    )

    assert observed.value == FETCHED_AT
    assert observed.source == "fetch"
    assert observed.date_inferred is True


def test_the_feed_is_preferred_over_fetch_time():
    # Publishers whose pages carry no machine-readable date still date their feed, and a
    # real publication time beats a stand-in every time.
    observed = resolve_observed_at(
        page_published_at=None, feed_published_at=PUBLISHED_AT, fetched_at=FETCHED_AT
    )

    assert observed.value == PUBLISHED_AT
    assert observed.source == "feed"
    assert observed.date_inferred is False


def test_the_page_is_preferred_over_the_feed():
    feed_time = datetime(2026, 8, 14, 11, 0, tzinfo=UTC)

    observed = resolve_observed_at(
        page_published_at=PUBLISHED_AT, feed_published_at=feed_time, fetched_at=FETCHED_AT
    )

    assert observed.value == PUBLISHED_AT
    assert observed.source == "page"


def test_a_backfilled_document_keeps_its_true_publication_time():
    # The data plan is explicit: backfilling with the load timestamp would destroy the
    # time series the whole product is built on.
    archived = datetime(2024, 3, 7, 8, 30, tzinfo=UTC)
    loaded_today = datetime(2026, 8, 14, 17, 5, tzinfo=UTC)

    observed = resolve_observed_at(
        page_published_at=archived, feed_published_at=None, fetched_at=loaded_today
    )

    assert observed.value == archived
    assert observed.value.year == 2024
    assert observed.date_inferred is False


def test_observed_at_is_always_utc_even_when_the_input_is_not():
    naive = PUBLISHED_AT.replace(tzinfo=None)

    observed = resolve_observed_at(
        page_published_at=naive, feed_published_at=None, fetched_at=FETCHED_AT
    )

    assert observed.value.tzinfo is not None
    assert observed.value == PUBLISHED_AT


def test_extraction_reports_the_pages_own_date_alongside_the_markdown():
    extraction = extract_markdown(WIRE_A, "https://a.example/x")

    assert extraction.published_at == PUBLISHED_AT
    assert extraction.date_source == "opengraph"
