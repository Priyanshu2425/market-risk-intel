"""Feed discovery. Hand-writing 48 registry rows from memory produced a 19% hit rate on
the first live check, which is the whole argument for probing instead of guessing."""

from __future__ import annotations

from src.ingest.discover import discover_feeds

FEED_BODY = "<?xml version='1.0'?><rss><channel><item><title>x</title></item></channel></rss>"


def responder(pages: dict[str, tuple[int, str]]):
    def fetch(url: str) -> tuple[int, str]:
        return pages.get(url, (404, ""))

    return fetch


def test_finds_declared_alternate_link_and_resolves_it_absolutely():
    html = """
    <html><head>
      <link rel="alternate" type="application/rss+xml" title="News" href="/news/feed.xml">
    </head></html>
    """
    fetch = responder(
        {
            "https://example.org/": (200, html),
            "https://example.org/news/feed.xml": (200, FEED_BODY),
        }
    )

    assert discover_feeds("https://example.org/", fetch=fetch) == [
        "https://example.org/news/feed.xml"
    ]


def test_finds_atom_links_too():
    html = '<link rel="alternate" type="application/atom+xml" href="https://example.org/atom">'
    fetch = responder({"https://example.org/": (200, html), "https://example.org/atom": (200, FEED_BODY)})

    assert discover_feeds("https://example.org/", fetch=fetch) == ["https://example.org/atom"]


def test_probes_conventional_paths_when_nothing_is_declared():
    fetch = responder(
        {
            "https://example.org/": (200, "<html><body>no link tags here</body></html>"),
            "https://example.org/feed": (200, FEED_BODY),
        }
    )

    assert discover_feeds("https://example.org/", fetch=fetch) == ["https://example.org/feed"]


def test_a_declared_link_that_does_not_serve_a_feed_is_not_returned():
    # Sites routinely keep a stale <link rel="alternate"> pointing at a dead path. The
    # registry row is only worth writing if something actually comes back.
    html = '<link rel="alternate" type="application/rss+xml" href="/gone.xml">'
    fetch = responder({"https://example.org/": (200, html)})

    assert discover_feeds("https://example.org/", fetch=fetch) == []


def test_a_200_that_is_html_rather_than_a_feed_is_not_returned():
    fetch = responder(
        {
            "https://example.org/": (200, "<html></html>"),
            "https://example.org/feed": (200, "<html><body>Page not found</body></html>"),
        }
    )

    assert discover_feeds("https://example.org/", fetch=fetch) == []


def test_comment_feeds_are_ignored():
    # WordPress sites advertise one; it is never the publication feed.
    html = """
    <link rel="alternate" type="application/rss+xml" href="/feed/">
    <link rel="alternate" type="application/rss+xml" href="/comments/feed/">
    """
    fetch = responder(
        {
            "https://example.org/": (200, html),
            "https://example.org/feed/": (200, FEED_BODY),
            "https://example.org/comments/feed/": (200, FEED_BODY),
        }
    )

    assert discover_feeds("https://example.org/", fetch=fetch) == ["https://example.org/feed/"]


def test_the_same_feed_declared_twice_is_returned_once():
    html = """
    <link rel="alternate" type="application/rss+xml" href="/feed">
    <link rel="alternate" type="application/atom+xml" href="https://example.org/feed">
    """
    fetch = responder({"https://example.org/": (200, html), "https://example.org/feed": (200, FEED_BODY)})

    assert discover_feeds("https://example.org/", fetch=fetch) == ["https://example.org/feed"]


def test_unreachable_homepage_yields_nothing_rather_than_raising():
    assert discover_feeds("https://example.org/", fetch=responder({})) == []
