"""HTML to markdown, and the publication time that goes with it (FR-104, FR-107).

Trafilatura is the extractor. The PRD names Jina Reader first with Trafilatura as the
fallback (D2), but Jina needs an API key and this repo is local-first (ADR-0002), so the
fallback is the path that is actually built and actually tested. Anything that wants to
put Jina in front of this only has to satisfy `Extraction`.

Nothing in this module touches the network. It takes HTML that is already on disk, which
is the whole point of writing the raw bytes first: re-extraction after a prompt change, a
Trafilatura upgrade, or a bug is a local operation, never a re-crawl.

## observed_at

CONTEXT.md: **observed at** is the document's publication time where parseable, **else its
fetch time**. It is the time axis of every aggregate, and it falls back — which is exactly
why it is a resolved value with a recorded provenance rather than a column read straight
off the page.

FR-107 fixes the order the page is interrogated in: JSON-LD, then OpenGraph, then a
`<time>` element, then the URL slug. If all four fail the feed's own date is used, and
only if that is absent too does fetch time apply, with `date_inferred` set so a downstream
aggregate can tell a real timestamp from a stand-in.

Backfilled documents carry their true publication time by construction: the backfill
supplies it as `feed_published_at` and the resolver prefers it over fetch time. Stamping a
2024 archive with today's date would destroy the series the product is built on
(data plan, "Important").
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Literal

# FR-104: an extraction that yields less than this is treated as a failure, not a short
# document. It is almost always a paywall interstitial or a cookie wall.
MIN_WORD_COUNT = 120

DateSource = Literal["json-ld", "opengraph", "time-element", "url-slug"]
ObservedAtSource = Literal["page", "feed", "fetch"]

_JSON_LD = re.compile(
    r"<script[^>]+type\s*=\s*[\"']application/ld\+json[\"'][^>]*>(.*?)</script>",
    re.IGNORECASE | re.DOTALL,
)
_META = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
_ATTR = re.compile(r"""(\w[\w:.-]*)\s*=\s*["']([^"']*)["']""")
_TIME_TAG = re.compile(r"<time\b([^>]*)>", re.IGNORECASE)

_OG_DATE_KEYS = (
    "article:published_time",
    "article:published",
    "og:published_time",
    "datepublished",
    "publishdate",
    "pubdate",
    "date",
    "dc.date",
    "dc.date.issued",
)

_JSON_LD_DATE_KEYS = ("datePublished", "dateCreated", "uploadDate", "datePosted")

# /2026/08/14/, /2026-08-14-, /2026/08/ — the last is a month-level slug and is deliberately
# not used: a document dated to the first of its month is a fabricated timestamp.
_SLUG_DATE = re.compile(r"(?<!\d)(20\d{2})[/\-_](0[1-9]|1[0-2])[/\-_](0[1-9]|[12]\d|3[01])(?!\d)")


@dataclass(frozen=True)
class Extraction:
    """The result of turning one page into markdown. `ok` is False for a page that
    produced nothing usable; the raw HTML is still on disk either way."""

    markdown: str
    title: str
    word_count: int
    ok: bool
    reason: str = ""
    published_at: datetime | None = None
    date_source: DateSource | None = None


@dataclass(frozen=True)
class ObservedAt:
    """**Observed at** and where it came from.

    `date_inferred` is True only when nothing datable was found and fetch time stood in —
    FR-107's flag, kept next to the value so no caller has to re-derive it.
    """

    value: datetime
    source: ObservedAtSource
    date_inferred: bool


def _as_utc(value: datetime) -> datetime:
    return (value if value.tzinfo else value.replace(tzinfo=UTC)).astimezone(UTC)


def parse_datetime(raw: str | None) -> datetime | None:
    """Best-effort parse of a date string off a web page, always returned in UTC.

    Handles ISO 8601 (including a trailing `Z`), RFC 2822 as feeds emit it, and a bare
    `YYYY-MM-DD`. Anything else returns None rather than a guess — a wrong timestamp is
    worse than an absent one, because only the absent one is flagged.
    """
    if not raw:
        return None
    text = raw.strip()
    if not text:
        return None

    candidate = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    try:
        return _as_utc(datetime.fromisoformat(candidate))
    except ValueError:
        pass

    try:
        return _as_utc(parsedate_to_datetime(text))
    except (TypeError, ValueError):
        pass

    match = re.match(r"(\d{4})-(\d{2})-(\d{2})", text)
    if match:
        year, month, day = (int(g) for g in match.groups())
        try:
            return datetime(year, month, day, tzinfo=UTC)
        except ValueError:
            return None
    return None


def _walk_json_ld(node: object) -> str | None:
    if isinstance(node, dict):
        for key in _JSON_LD_DATE_KEYS:
            value = node.get(key)
            if isinstance(value, str) and value.strip():
                return value
        for value in node.values():
            found = _walk_json_ld(value)
            if found:
                return found
    elif isinstance(node, list):
        for item in node:
            found = _walk_json_ld(item)
            if found:
                return found
    return None


def _from_json_ld(html: str) -> datetime | None:
    for block in _JSON_LD.findall(html):
        try:
            payload = json.loads(block.strip())
        except (json.JSONDecodeError, ValueError):
            continue
        parsed = parse_datetime(_walk_json_ld(payload))
        if parsed:
            return parsed
    return None


def _from_meta(html: str) -> datetime | None:
    for tag in _META.findall(html):
        attrs = {k.lower(): v for k, v in _ATTR.findall(tag)}
        name = (attrs.get("property") or attrs.get("name") or attrs.get("itemprop") or "").lower()
        if name in _OG_DATE_KEYS:
            parsed = parse_datetime(attrs.get("content"))
            if parsed:
                return parsed
    return None


def _from_time_element(html: str) -> datetime | None:
    for raw_attrs in _TIME_TAG.findall(html):
        attrs = {k.lower(): v for k, v in _ATTR.findall(raw_attrs)}
        parsed = parse_datetime(attrs.get("datetime"))
        if parsed:
            return parsed
    return None


def _from_url_slug(url: str) -> datetime | None:
    match = _SLUG_DATE.search(url)
    if not match:
        return None
    year, month, day = (int(g) for g in match.groups())
    try:
        return datetime(year, month, day, tzinfo=UTC)
    except ValueError:
        return None


def parse_published_at(html: str, url: str = "") -> tuple[datetime | None, DateSource | None]:
    """FR-107's chain, in order: JSON-LD, OpenGraph, `<time>`, URL slug.

    Order is by reliability, not convenience. JSON-LD is machine-authored for exactly this
    purpose; a URL slug is a last resort that is right about the day and silent about the
    hour.
    """
    for parse, label in (
        (lambda: _from_json_ld(html), "json-ld"),
        (lambda: _from_meta(html), "opengraph"),
        (lambda: _from_time_element(html), "time-element"),
        (lambda: _from_url_slug(url), "url-slug"),
    ):
        found = parse()
        if found is not None:
            return found, label  # type: ignore[return-value]
    return None, None


def resolve_observed_at(
    *,
    page_published_at: datetime | None,
    feed_published_at: datetime | None,
    fetched_at: datetime,
) -> ObservedAt:
    """Resolve **observed at**, and say which of the three it is.

    Page over feed over fetch. The page is the publisher's own statement about its
    document; the feed is the publisher's statement about its list, which for updated
    entries is the time the *list* changed. Fetch time is not a publication time at all,
    which is what `date_inferred` records.
    """
    if page_published_at is not None:
        return ObservedAt(value=_as_utc(page_published_at), source="page", date_inferred=False)
    if feed_published_at is not None:
        return ObservedAt(value=_as_utc(feed_published_at), source="feed", date_inferred=False)
    return ObservedAt(value=_as_utc(fetched_at), source="fetch", date_inferred=True)


def _title_from_html(html: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    if match:
        return re.sub(r"\s+", " ", match.group(1)).strip()
    match = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.IGNORECASE | re.DOTALL)
    if match:
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", match.group(1))).strip()
    return ""


def extract_markdown(
    html: str,
    url: str = "",
    *,
    min_word_count: int = MIN_WORD_COUNT,
) -> Extraction:
    """HTML -> markdown, plus the page's own publication time.

    Never raises: a page that cannot be extracted returns `ok=False` with a reason, so one
    bad document cannot end a crawl. Trafilatura is imported lazily because this module is
    also the home of the date chain, which several callers want without paying for the
    extractor import.
    """
    published_at, date_source = parse_published_at(html, url)
    title = _title_from_html(html)

    if not html.strip():
        return Extraction("", title, 0, ok=False, reason="empty html")

    try:
        import trafilatura
    except ImportError as exc:  # pragma: no cover - dependency is pinned in pyproject
        return Extraction("", title, 0, ok=False, reason=f"trafilatura unavailable: {exc}")

    try:
        markdown = trafilatura.extract(
            html,
            url=url or None,
            output_format="markdown",
            include_comments=False,
            include_tables=True,
            favor_precision=True,
        )
    except Exception as exc:  # noqa: BLE001 — deliberate: see below
        # Blanket, and it stays blanket. Trafilatura raises whatever lxml raises on
        # malformed markup, and the set is neither documented nor stable across versions.
        # One unparseable page must cost one document, never the rest of the crawl.
        return Extraction(
            "", title, 0, ok=False, reason=f"trafilatura raised {type(exc).__name__}: {exc}"
        )

    markdown = (markdown or "").strip()
    word_count = len(markdown.split())

    if not markdown:
        return Extraction(
            "", title, 0, ok=False, reason="extractor returned no text",
            published_at=published_at, date_source=date_source,
        )
    if word_count < min_word_count:
        # FR-104. Usually a consent wall or a paywall interstitial rather than a real
        # short document, and either way it is not worth an enrichment call.
        return Extraction(
            markdown, title, word_count, ok=False,
            reason=f"only {word_count} words, below the {min_word_count}-word floor",
            published_at=published_at, date_source=date_source,
        )

    return Extraction(
        markdown, title, word_count, ok=True,
        published_at=published_at, date_source=date_source,
    )
