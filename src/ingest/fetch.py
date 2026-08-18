"""The fetcher (FR-101 – FR-107): registry in, stored documents out.

Every request in this project goes through `PoliteFetcher.fetch`, and that method does
three things before it touches the network, in this order:

1. **Asks `RobotsCache`.** A disallowed URL is never requested — the transport is not
   called at all, so there is no code path where a `robots_denied` verdict is followed by
   an HTTP request.
2. **Honours any `Crawl-delay`** the host publishes, when it is stricter than our rate.
3. **Takes a token from that domain's bucket** (FR-102). An unthrottled pass over this
   same registry is what got this machine hard-blocked by SEC, host-wide, for minutes.

And one thing after: a `403` or a throttle signal makes the *domain slower* and ends this
pass for it. There is no retry, no second attempt down another path, and no second
User-Agent. `MarketRiskIntelBot` is the only string this crawler ever sends. Nine
publishers already answer it with 403 and ADR-0004 records that as the accepted outcome,
not a problem to route around.

## Order of operations per document, and why it is this order

    fetch  ->  write raw HTML  ->  extract markdown  ->  dedup  ->  emit

**Raw HTML lands on disk before the extractor runs** (FR-106). A better prompt, a
Trafilatura upgrade or a bug fix must never require asking the publisher again. And
**near-duplicates are dropped before enrichment** (FR-105, CONTEXT.md) so syndicated wire
copy cannot inflate signal counts — but *after* the raw write, so the dropped document is
still auditable on disk.

Transport, clocks and sleep are injected. The tests in `tests/test_fetch.py` never open a
socket.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, Protocol

from src.ingest.dedup import (
    NearDuplicateIndex,
    SeenDocument,
    simhash,
    url_fingerprint,
)
from src.ingest.extract import Extraction, extract_markdown, parse_datetime, resolve_observed_at
from src.ingest.ratelimit import DomainRateLimiter
from src.ingest.registry import Source, load_registry
from src.ingest.robots import USER_AGENT, RobotsCache, RobotsFetch

DEFAULT_DATA_ROOT = Path("data")
TIMEOUT_SECONDS = 30.0  # ecb.europa.eu regularly needs >20s

# "Slow down." The host is still willing to talk to us; it wants less of us.
THROTTLE_STATUSES = frozenset({429, 503, 0})
# "No." Not a rate signal — a refusal of this agent. SEC also uses 403 for rate blocks,
# which is why both land in the same place: back the domain off and stop.
REFUSAL_STATUSES = frozenset({401, 403, 451})

Outcome = Literal["fetched", "robots_denied", "throttled", "refused", "error"]


# ── HTTP ──────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Response:
    status: int
    body: str
    headers: dict[str, str] = field(default_factory=dict)


class Transport(Protocol):
    def __call__(self, url: str, *, user_agent: str) -> Response: ...


@dataclass(frozen=True)
class FetchResult:
    url: str
    status: int
    body: str
    fetched_at: datetime
    outcome: Outcome
    reason: str = ""
    waited_seconds: float = 0.0

    @property
    def ok(self) -> bool:
        return self.outcome == "fetched" and self.status == 200


def httpx_transport(url: str, *, user_agent: str) -> Response:
    """The real transport. One request, no retry, no redirect trickery — just follow
    ordinary redirects and report what came back."""
    import httpx

    try:
        response = httpx.get(
            url,
            timeout=TIMEOUT_SECONDS,
            follow_redirects=True,
            headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"},
        )
        return Response(
            status=response.status_code,
            body=response.text,
            headers={k.lower(): v for k, v in response.headers.items()},
        )
    except httpx.HTTPError as exc:  # DNS, TLS, timeout — status 0 means "never completed"
        return Response(status=0, body="", headers={"x-error": str(exc)})


@dataclass
class PoliteFetcher:
    """robots.txt, then the token bucket, then one request. In that order, always."""

    transport: Transport = httpx_transport
    robots: RobotsCache | None = None
    limiter: DomainRateLimiter = field(default_factory=DomainRateLimiter)
    now: Callable[[], datetime] = lambda: datetime.now(UTC)
    user_agent: str = USER_AGENT
    log: Callable[[str], None] = lambda message: None

    def __post_init__(self) -> None:
        if self.robots is None:
            self.robots = RobotsCache(fetcher=self._robots_fetch)

    def _robots_fetch(self, url: str) -> RobotsFetch:
        # robots.txt is itself a request to the host, so it is rate limited too.
        self.limiter.acquire(url)
        response = self.transport(url, user_agent=self.user_agent)
        return RobotsFetch(status=response.status, text=response.body)

    def fetch(self, url: str) -> FetchResult:
        assert self.robots is not None
        policy = self.robots.policy_for(url)

        if not policy.allows(url, self.user_agent):
            # FR-103: skipped and logged, never silently retried.
            self.log(f"robots.txt disallows {url} for {self.user_agent} — not fetched")
            return FetchResult(
                url=url,
                status=0,
                body="",
                fetched_at=self.now(),
                outcome="robots_denied",
                reason=f"robots.txt disallows {url} for {self.user_agent}",
            )

        self.limiter.note_crawl_delay(url, policy.crawl_delay_seconds(self.user_agent))
        waited = self.limiter.acquire(url)

        response = self.transport(url, user_agent=self.user_agent)
        fetched_at = self.now()

        if response.status in REFUSAL_STATUSES:
            # The publisher has said no to this declared agent. ADR-0004: the response to
            # a no is to drop the source, not to change the string or come back disguised.
            cooldown = self.limiter.penalise(url)
            self.log(f"{response.status} from {url} — backing off {cooldown:.0f}s, not retrying")
            return FetchResult(
                url=url, status=response.status, body="", fetched_at=fetched_at,
                outcome="refused", waited_seconds=waited,
                reason=f"{response.status} to a declared agent; no retry, {cooldown:.0f}s cooldown",
            )

        if response.status in THROTTLE_STATUSES:
            cooldown = self.limiter.penalise(url, _retry_after(response))
            self.log(f"{response.status} from {url} — backing off {cooldown:.0f}s")
            return FetchResult(
                url=url, status=response.status, body="", fetched_at=fetched_at,
                outcome="throttled", waited_seconds=waited,
                reason=f"throttle signal {response.status}; {cooldown:.0f}s cooldown, no retry",
            )

        if response.status != 200:
            return FetchResult(
                url=url, status=response.status, body="", fetched_at=fetched_at,
                outcome="error", waited_seconds=waited, reason=f"expected 200, got {response.status}",
            )

        return FetchResult(
            url=url, status=200, body=response.body, fetched_at=fetched_at,
            outcome="fetched", waited_seconds=waited,
        )


def _retry_after(response: Response) -> float | None:
    """A host that names its own cooldown gets to set it, provided it is longer than
    ours. A shorter one is ignored — we are already the more cautious party."""
    raw = response.headers.get("retry-after")
    if not raw:
        return None
    try:
        return max(0.0, float(raw.strip()))
    except ValueError:
        return None


# ── storage (FR-106) ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class StoredDocument:
    doc_id: str
    url: str
    directory: Path
    raw_path: Path
    already_present: bool = False


@dataclass
class DocumentStore:
    """Immutable on-disk store. `data/` is gitignored and stays that way.

        data/documents/{yyyy}/{mm}/{dd}/{doc_id}/raw.html
                                               /extracted.md
                                               /meta.json

    The date partition is **fetch** date, because that is the only date known at the
    moment the raw bytes must be written — publication time is not parseable until the
    HTML exists. **Observed at** lives in `meta.json`, which is where every consumer reads
    it from; the directory name is storage layout and nothing reads a timestamp off it.

    Raw HTML is written once. A re-crawl of the same URL finds the document already
    present and leaves the original bytes alone, so `extracted.md` can always be regenerated
    from exactly what the publisher served.
    """

    root: Path = DEFAULT_DATA_ROOT
    documents_dir: str = "documents"

    @property
    def base(self) -> Path:
        return Path(self.root) / self.documents_dir

    @staticmethod
    def document_id(url: str) -> str:
        return url_fingerprint(url)

    def locate(self, doc_id: str) -> Path | None:
        matches = sorted(self.base.glob(f"*/*/*/{doc_id}"))
        return matches[0] if matches else None

    def has(self, url: str) -> bool:
        return self.locate(self.document_id(url)) is not None

    def write_raw(self, url: str, html: str, fetched_at: datetime) -> StoredDocument:
        """Write the bytes the publisher served, before anything is derived from them."""
        doc_id = self.document_id(url)
        existing = self.locate(doc_id)
        if existing is not None:
            return StoredDocument(doc_id, url, existing, existing / "raw.html", already_present=True)

        stamp = fetched_at.astimezone(UTC)
        directory = self.base / f"{stamp:%Y}" / f"{stamp:%m}" / f"{stamp:%d}" / doc_id
        directory.mkdir(parents=True, exist_ok=True)
        raw_path = directory / "raw.html"
        raw_path.write_text(html, encoding="utf-8")
        return StoredDocument(doc_id, url, directory, raw_path)

    def read_raw(self, doc_id: str) -> str:
        directory = self.locate(doc_id)
        if directory is None:
            raise FileNotFoundError(f"no stored document {doc_id} under {self.base}")
        return (directory / "raw.html").read_text(encoding="utf-8")

    def write_markdown(self, doc_id: str, markdown: str) -> Path:
        directory = self.locate(doc_id)
        if directory is None:
            raise FileNotFoundError(f"no stored document {doc_id} under {self.base}")
        path = directory / "extracted.md"
        path.write_text(markdown, encoding="utf-8")
        return path

    def write_meta(self, doc_id: str, meta: dict) -> Path:
        directory = self.locate(doc_id)
        if directory is None:
            raise FileNotFoundError(f"no stored document {doc_id} under {self.base}")
        path = directory / "meta.json"
        path.write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
        return path

    def read_meta(self, doc_id: str) -> dict:
        directory = self.locate(doc_id)
        if directory is None:
            raise FileNotFoundError(f"no stored document {doc_id} under {self.base}")
        return json.loads((directory / "meta.json").read_text(encoding="utf-8"))

    def document_ids(self) -> list[str]:
        return sorted(p.name for p in self.base.glob("*/*/*/*") if p.is_dir())


def reextract(doc_id: str, store: DocumentStore, url: str = "") -> Extraction:
    """Re-run extraction from disk. No network, by construction — this function has no
    transport to call. This is the payoff for FR-106 and the reason the raw write is not
    an optimisation."""
    html = store.read_raw(doc_id)
    if not url:
        try:
            url = store.read_meta(doc_id).get("url", "")
        except FileNotFoundError:
            url = ""
    return extract_markdown(html, url)


# ── feeds ─────────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class FeedEntry:
    url: str
    title: str = ""
    published_at: datetime | None = None


def parse_feed(body: str) -> list[FeedEntry]:
    """Feed body -> entries, newest first as the publisher ordered them.

    The feed's date is kept because it is the second-best answer for **observed at** and
    the only answer for publishers whose pages carry no machine-readable date at all.
    """
    import feedparser

    parsed = feedparser.parse(body)
    entries: list[FeedEntry] = []
    seen: set[str] = set()
    for entry in parsed.entries:
        link = (entry.get("link") or "").strip()
        if not link or link in seen:
            continue
        seen.add(link)
        raw_date = entry.get("published") or entry.get("updated") or entry.get("created")
        entries.append(
            FeedEntry(
                url=link,
                title=(entry.get("title") or "").strip(),
                published_at=parse_datetime(raw_date),
            )
        )
    return entries


# ── the crawl ─────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Document:
    """One fetched page, stored and ready for enrichment. CONTEXT.md's **Document**."""

    doc_id: str
    source_id: str
    url: str
    title: str
    markdown: str
    word_count: int
    simhash: int
    observed_at: datetime
    observed_at_source: str
    date_inferred: bool
    published_at: datetime | None
    fetched_at: datetime
    trust_weight: float
    raw_path: str
    markdown_path: str

    def meta(self) -> dict:
        data = asdict(self)
        data.pop("markdown")
        return data


@dataclass
class CrawlStats:
    feeds_fetched: int = 0
    feeds_failed: int = 0
    entries_seen: int = 0
    already_stored: int = 0
    fetched: int = 0
    robots_denied: int = 0
    refused: int = 0
    throttled: int = 0
    errors: int = 0
    extraction_failed: int = 0
    near_duplicates_dropped: int = 0
    documents: int = 0

    def add(self, other: CrawlStats) -> None:
        for key, value in vars(other).items():
            setattr(self, key, getattr(self, key) + value)

    def line(self) -> str:
        return (
            f"{self.documents} documents; {self.fetched} pages fetched, "
            f"{self.near_duplicates_dropped} near-duplicates dropped, "
            f"{self.extraction_failed} extractions failed, "
            f"{self.already_stored} already stored, {self.robots_denied} robots-denied, "
            f"{self.refused} refused, {self.throttled} throttled, {self.errors} errors"
        )


def crawl_source(
    source: Source,
    *,
    fetcher: PoliteFetcher,
    store: DocumentStore,
    index: NearDuplicateIndex,
    max_documents: int = 10,
    log: Callable[[str], None] = lambda message: None,
) -> tuple[list[Document], CrawlStats]:
    """Fetch one source's feed and the new documents behind it.

    A disabled source is never reached here — `crawl` filters it out — but the guard is
    repeated because "a disabled source stays disabled" is a compliance gate, not a
    convention (ADR-0004).
    """
    stats = CrawlStats()
    if not source.enabled:
        return [], stats

    feed = fetcher.fetch(source.url)
    if not feed.ok:
        stats.feeds_failed = 1
        _count_outcome(stats, feed.outcome)
        log(f"{source.id}: feed unavailable — {feed.reason or feed.status}")
        return [], stats
    stats.feeds_fetched = 1

    entries = parse_feed(feed.body)
    log(f"{source.id}: {len(entries)} entries in feed")

    documents: list[Document] = []
    for entry in entries:
        if len(documents) >= max_documents:
            break
        stats.entries_seen += 1

        if store.has(entry.url):
            # Tier 1 of FR-105's two-tier dedup: the exact URL, already on disk.
            stats.already_stored += 1
            continue

        page = fetcher.fetch(entry.url)
        if not page.ok:
            _count_outcome(stats, page.outcome)
            if page.outcome in ("refused", "throttled"):
                # The host has asked us to stop. Stop — for this source, this pass.
                log(f"{source.id}: {page.reason} — abandoning this source for this pass")
                break
            continue
        stats.fetched += 1

        document = _ingest_page(
            source=source, entry=entry, page=page, store=store, index=index, stats=stats, log=log
        )
        if document is not None:
            documents.append(document)

    stats.documents = len(documents)
    return documents, stats


def _ingest_page(
    *,
    source: Source,
    entry: FeedEntry,
    page: FetchResult,
    store: DocumentStore,
    index: NearDuplicateIndex,
    stats: CrawlStats,
    log: Callable[[str], None],
) -> Document | None:
    # FR-106. Before anything is derived from these bytes, they are on disk.
    stored = store.write_raw(entry.url, page.body, page.fetched_at)

    extraction = extract_markdown(page.body, entry.url)
    observed = resolve_observed_at(
        page_published_at=extraction.published_at,
        feed_published_at=entry.published_at,
        fetched_at=page.fetched_at,
    )

    if not extraction.ok:
        stats.extraction_failed += 1
        store.write_meta(
            stored.doc_id,
            {
                "doc_id": stored.doc_id,
                "source_id": source.id,
                "url": entry.url,
                "status": "extraction_failed",
                "reason": extraction.reason,
                "fetched_at": page.fetched_at,
                "observed_at": observed.value,
                "observed_at_source": observed.source,
                "date_inferred": observed.date_inferred,
            },
        )
        log(f"{source.id}: extraction failed for {entry.url} — {extraction.reason}")
        return None

    fingerprint = simhash(extraction.markdown)
    duplicate = index.find_near_duplicate(fingerprint, observed.value)
    if duplicate is not None:
        # CONTEXT.md: a near-duplicate is a hard drop before enrichment, so syndicated
        # wire copy cannot inflate signal counts. The raw HTML above stays on disk, and
        # meta records what it duplicated, so the drop is auditable rather than silent.
        stats.near_duplicates_dropped += 1
        store.write_meta(
            stored.doc_id,
            {
                "doc_id": stored.doc_id,
                "source_id": source.id,
                "url": entry.url,
                "status": "near_duplicate",
                "duplicate_of": duplicate.doc_id,
                "duplicate_of_url": duplicate.url,
                "simhash": fingerprint,
                "fetched_at": page.fetched_at,
                "observed_at": observed.value,
                "observed_at_source": observed.source,
                "date_inferred": observed.date_inferred,
            },
        )
        log(f"{source.id}: {entry.url} is a near-duplicate of {duplicate.url} — dropped")
        return None

    markdown_path = store.write_markdown(stored.doc_id, extraction.markdown)
    document = Document(
        doc_id=stored.doc_id,
        source_id=source.id,
        url=entry.url,
        # Feed title first. Measured on the live run: RBI serves every press release under
        # the same `<title>` ("Press Releases | Official Website of Reserve Bank of
        # India") and carries no per-document `<h1>`, so the page title is the site's name
        # and the feed entry is the only per-document label the publisher gives.
        title=entry.title or extraction.title,
        markdown=extraction.markdown,
        word_count=extraction.word_count,
        simhash=fingerprint,
        observed_at=observed.value,
        observed_at_source=observed.source,
        date_inferred=observed.date_inferred,
        published_at=extraction.published_at or entry.published_at,
        fetched_at=page.fetched_at,
        trust_weight=source.trust_weight,
        raw_path=str(stored.raw_path),
        markdown_path=str(markdown_path),
    )
    store.write_meta(stored.doc_id, {"status": "stored", **document.meta()})
    index.add(
        doc_id=document.doc_id,
        url=document.url,
        simhash_value=fingerprint,
        observed_at=document.observed_at,
        source_id=source.id,
    )
    return document


def _count_outcome(stats: CrawlStats, outcome: str) -> None:
    counters = {
        "robots_denied": "robots_denied",
        "refused": "refused",
        "throttled": "throttled",
        "error": "errors",
    }
    attribute = counters.get(outcome)
    if attribute:
        setattr(stats, attribute, getattr(stats, attribute) + 1)


def crawl(
    sources: list[Source],
    *,
    fetcher: PoliteFetcher,
    store: DocumentStore,
    index: NearDuplicateIndex,
    max_documents_per_source: int = 10,
    log: Callable[[str], None] = lambda message: None,
) -> tuple[list[Document], CrawlStats]:
    """Crawl the enabled sources. Disabled rows are skipped without a request."""
    documents: list[Document] = []
    total = CrawlStats()
    for source in sources:
        if not source.enabled:
            continue
        found, stats = crawl_source(
            source,
            fetcher=fetcher,
            store=store,
            index=index,
            max_documents=max_documents_per_source,
            log=log,
        )
        documents.extend(found)
        total.add(stats)
    total.documents = len(documents)
    return documents, total


# ── CLI ───────────────────────────────────────────────────────────────────────


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m src.ingest.fetch",
        description="Fetch and extract documents from the source registry.",
    )
    parser.add_argument("registry", nargs="?", default="config/sources.toml")
    parser.add_argument("--data-root", default=str(DEFAULT_DATA_ROOT))
    parser.add_argument(
        "--source-id",
        action="append",
        default=[],
        help="restrict the pass to these registry ids (repeatable). Default is every "
        "enabled source, which is a full crawl — be deliberate about that.",
    )
    parser.add_argument("--max-documents", type=int, default=5, help="per source")
    parser.add_argument(
        "--rate",
        type=float,
        default=None,
        help="requests per second per domain; the default is FR-102's 1 per 2s. Raising "
        "it is how the SEC block in docs/source-verification.md happened.",
    )
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])

    sources = [s for s in load_registry(args.registry) if s.enabled]
    if args.source_id:
        wanted = set(args.source_id)
        sources = [s for s in sources if s.id in wanted]
        missing = wanted - {s.id for s in sources}
        if missing:
            print(f"no enabled source with id: {', '.join(sorted(missing))}", file=sys.stderr)
            return 2

    def log(message: str) -> None:
        print(message, flush=True)

    root = Path(args.data_root)
    store = DocumentStore(root=root)
    index_path = root / "dedup" / "seen.jsonl"
    index = NearDuplicateIndex.load(index_path)
    index.prune(datetime.now(UTC))

    limiter = DomainRateLimiter(**({"default_rate_per_second": args.rate} if args.rate else {}))
    fetcher = PoliteFetcher(limiter=limiter, log=log)

    log(f"{len(sources)} sources, up to {args.max_documents} documents each, "
        f"agent {USER_AGENT!r}")
    documents, stats = crawl(
        sources,
        fetcher=fetcher,
        store=store,
        index=index,
        max_documents_per_source=args.max_documents,
        log=log,
    )
    index.save(index_path)

    log("")
    log(stats.line())
    for document in documents:
        log(
            f"  {document.source_id}  {document.word_count:>5}w  "
            f"observed_at={document.observed_at:%Y-%m-%d %H:%M}Z "
            f"({document.observed_at_source})  {document.title[:70]}"
        )
    return 0 if documents or not sources else 1


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "CrawlStats",
    "Document",
    "DocumentStore",
    "FeedEntry",
    "FetchResult",
    "NearDuplicateIndex",
    "PoliteFetcher",
    "Response",
    "SeenDocument",
    "StoredDocument",
    "crawl",
    "crawl_source",
    "httpx_transport",
    "main",
    "parse_feed",
    "reextract",
]
