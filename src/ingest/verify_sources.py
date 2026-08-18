"""Check the registry against the live web.

`robots_ok` and every URL in config/sources.toml are typed by a human, and a registry
that has drifted from reality is worse than no registry — it reads as verified. This is
the tool that keeps the file honest:

    python -m src.ingest.verify_sources config/sources.toml

It reports, per source: whether the URL still resolves, whether the feed carries items,
and whether robots.txt actually permits the fetch the row claims it permits.
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from src.ingest.registry import Source, load_registry
from src.ingest.robots import USER_AGENT, RobotsCache, RobotsFetch

# (status, body). status 0 means the request never completed.
Fetch = Callable[[str], tuple[int, str]]

TIMEOUT_SECONDS = 30.0  # ecb.europa.eu regularly needs >20s for its disclaimer page
REQUEST_SPACING_SECONDS = 1.5
BACKOFF_SECONDS = 30.0
THROTTLE_SIGNALS = (0, 403, 429, 503)  # timeout, rate-block, too-many-requests, unavailable
_ITEM_MARKERS = ("<item", "<entry")


@dataclass
class Verdict:
    source_id: str
    ok: bool
    status: int | None = None
    robots_allows: bool | None = None
    problems: list[str] = field(default_factory=list)
    skipped: bool = False

    def line(self) -> str:
        if self.skipped:
            return f"SKIP  {self.source_id} (disabled)"
        mark = "PASS " if self.ok else "FAIL "
        tail = f" — {'; '.join(self.problems)}" if self.problems else ""
        return f"{mark} {self.source_id} [{self.status}]{tail}"


def check_source(source: Source, *, fetch: Fetch, robots_cache: RobotsCache) -> Verdict:
    if not source.enabled:
        return Verdict(source_id=source.id, ok=True, skipped=True)

    problems: list[str] = []

    robots_allows = robots_cache.allows(source.url, USER_AGENT)
    if not robots_allows:
        problems.append(
            f"robots.txt disallows {source.url} for {USER_AGENT}, but the row says "
            f"robots_ok = {str(source.robots_ok).lower()}"
        )

    status, body = fetch(source.url)
    if status == 0:
        problems.append("request failed before a response arrived")
    elif status != 200:
        problems.append(f"expected 200, got {status}")
    elif source.kind == "rss" and not any(m in body.lower() for m in _ITEM_MARKERS):
        problems.append("feed returned 200 but contains no <item>/<entry> elements")

    tos_status, _ = fetch(source.tos_url)
    if tos_status != 200:
        problems.append(f"tos_url {source.tos_url} returned {tos_status}")

    return Verdict(
        source_id=source.id,
        ok=not problems,
        status=status,
        robots_allows=robots_allows,
        problems=problems,
    )


def _httpx_once(url: str) -> tuple[int, str]:
    import httpx

    try:
        response = httpx.get(
            url,
            timeout=TIMEOUT_SECONDS,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )
        return response.status_code, response.text
    except httpx.HTTPError as exc:  # DNS, TLS, timeout — no response to report
        return 0, str(exc)


def _httpx_fetch(url: str) -> tuple[int, str]:
    """One request, with a single backoff retry on the answers that mean 'slow down'.

    Politeness, not rate limiting. SEC answers a burst with 403 "Request Rate Threshold
    Exceeded" and ECB simply stops responding; both recover after a pause. This is the
    argument for FR-102's per-domain token bucket in the real fetcher — a verification
    pass should not have to guess at a host's patience.
    """
    time.sleep(REQUEST_SPACING_SECONDS)
    status, body = _httpx_once(url)

    if status in THROTTLE_SIGNALS:
        time.sleep(BACKOFF_SECONDS)
        status, body = _httpx_once(url)

    return status, body


def _httpx_robots(url: str) -> RobotsFetch:
    status, text = _httpx_fetch(url)
    return RobotsFetch(status=status, text=text)


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    path = Path(argv[0]) if argv else Path("config/sources.toml")

    sources = load_registry(path)
    cache = RobotsCache(fetcher=_httpx_robots)

    # Six Fed rows share one ToS page, and re-fetching it six times is how a verification
    # pass turns into the thing it is meant to prevent. One request per distinct URL.
    seen: dict[str, tuple[int, str]] = {}

    def fetch_once(url: str) -> tuple[int, str]:
        if url not in seen:
            seen[url] = _httpx_fetch(url)
        return seen[url]

    verdicts = [check_source(s, fetch=fetch_once, robots_cache=cache) for s in sources]
    for verdict in verdicts:
        print(verdict.line(), flush=True)

    failed = [v for v in verdicts if not v.ok]
    checked = [v for v in verdicts if not v.skipped]
    print(f"\n{len(checked) - len(failed)}/{len(checked)} sources verified, {len(failed)} failing")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
