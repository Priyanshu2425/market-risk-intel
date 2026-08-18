"""Feed discovery — given a homepage, find the RSS/Atom feed behind it.

Data plan §2.2 budgets a day for hand-writing tier-1 registry rows. The first live check
of 48 hand-written rows passed 9. Memory is a bad source of URLs; the site is the only
authority on where its feed lives.

Two steps, in order:
  1. Read `<link rel="alternate" type="application/rss+xml|atom+xml">` from the homepage.
  2. Probe conventional paths.

Either way the candidate is fetched and must actually return feed markup. A declared
link pointing at a dead path is common, and a 200 that serves an HTML error page is
worse than a 404 because it looks like success.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from urllib.parse import urljoin

Fetch = Callable[[str], tuple[int, str]]

CONVENTIONAL_PATHS = (
    "/feed",
    "/rss",
    "/rss.xml",
    "/feed.xml",
    "/atom.xml",
    "/index.xml",
    "/feeds/all.xml",
    "/en/rss.xml",
)

_LINK_TAG = re.compile(r"<link\b[^>]*>", re.IGNORECASE)
_ATTR = re.compile(r"""(\w[\w-]*)\s*=\s*["']([^"']*)["']""")

_FEED_ROOTS = ("<rss", "<feed", "<rdf:rdf")
_FEED_ITEMS = ("<item", "<entry")

# A comment feed is advertised alongside the real one on every WordPress site and never
# carries publications.
_JUNK_MARKERS = ("comments/feed", "comment-feed", "/comments")


def looks_like_a_feed(body: str) -> bool:
    lowered = body[:20_000].lower()
    return any(r in lowered for r in _FEED_ROOTS) and any(i in lowered for i in _FEED_ITEMS)


def declared_feed_urls(html: str, base_url: str) -> list[str]:
    """Feed URLs the page advertises, absolute and de-duplicated, in document order."""
    found: list[str] = []
    for tag in _LINK_TAG.findall(html):
        attrs = {k.lower(): v for k, v in _ATTR.findall(tag)}
        if "alternate" not in attrs.get("rel", "").lower():
            continue
        if not any(t in attrs.get("type", "").lower() for t in ("rss+xml", "atom+xml")):
            continue
        href = attrs.get("href", "").strip()
        if not href or any(j in href.lower() for j in _JUNK_MARKERS):
            continue
        absolute = urljoin(base_url, href)
        if absolute not in found:
            found.append(absolute)
    return found


def discover_feeds(homepage: str, *, fetch: Fetch) -> list[str]:
    """Feed URLs for `homepage` that were fetched and confirmed to serve feed markup."""
    status, body = fetch(homepage)
    candidates = declared_feed_urls(body, homepage) if status == 200 else []
    candidates += [
        urljoin(homepage, path) for path in CONVENTIONAL_PATHS if urljoin(homepage, path) not in candidates
    ]

    confirmed: list[str] = []
    for url in candidates:
        c_status, c_body = fetch(url)
        if c_status == 200 and looks_like_a_feed(c_body) and url not in confirmed:
            confirmed.append(url)
    return confirmed
