"""Near-duplicate detection (FR-105).

CONTEXT.md is strict about the distinction these tests defend: a **near-duplicate** is a
hard drop, and **novelty** is a continuous score on documents that survived. Nothing here
returns a similarity number for a caller to threshold differently later.

The positive case is one wire story as two sites ran it — same body, different headline,
different byline, different chrome. The negative is a different story of similar length in
the same register, which is the case that matters: two central-bank rate stories look far
more alike to a bag of words than two random web pages do.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from src.ingest.dedup import (
    DEDUP_WINDOW_DAYS,
    NEAR_DUPLICATE_MAX_DISTANCE,
    NearDuplicateIndex,
    hamming_distance,
    simhash,
    url_fingerprint,
)
from src.ingest.extract import extract_markdown
from tests.wire_fixtures import UNRELATED, WIRE_A, WIRE_B

NOW = datetime(2026, 8, 14, 12, 0, tzinfo=UTC)


def markdown(html: str, url: str) -> str:
    extraction = extract_markdown(html, url)
    assert extraction.ok, extraction.reason
    return extraction.markdown


SYNDICATED_A = markdown(WIRE_A, "https://a.example/2026/08/14/rbi-holds-repo-rate")
SYNDICATED_B = markdown(WIRE_B, "https://b.example/news/rbi-on-hold")
DIFFERENT = markdown(UNRELATED, "https://a.example/2026/08/13/ecb-cuts-deposit-rate")


def index_with(*documents: tuple[str, str, datetime]) -> NearDuplicateIndex:
    index = NearDuplicateIndex()
    for url, text, observed_at in documents:
        index.add(
            doc_id=url_fingerprint(url),
            url=url,
            simhash_value=simhash(text),
            observed_at=observed_at,
        )
    return index


# ── the hash ──────────────────────────────────────────────────────────────────


def test_identical_text_hashes_identically():
    assert simhash(SYNDICATED_A) == simhash(SYNDICATED_A)


def test_empty_text_does_not_blow_up():
    assert simhash("") == 0


def test_hamming_distance_counts_differing_bits():
    assert hamming_distance(0b1011, 0b1000) == 2


# ── the rule ──────────────────────────────────────────────────────────────────


def test_the_same_wire_story_from_two_sites_is_a_near_duplicate():
    # Reworded headline, different byline, different navigation and footer, same body.
    index = index_with(("https://a.example/rbi", SYNDICATED_A, NOW))

    hit = index.find_near_duplicate(simhash(SYNDICATED_B), NOW)

    assert hit is not None
    assert hit.url == "https://a.example/rbi"


def test_two_genuinely_different_documents_are_not_near_duplicates():
    # Both are central-bank rate stories of similar length and register — the hard case,
    # not two random pages.
    index = index_with(("https://a.example/rbi", SYNDICATED_A, NOW))

    assert index.find_near_duplicate(simhash(DIFFERENT), NOW) is None


def test_the_margin_either_side_of_the_threshold_is_recorded():
    # A guard on the calibration itself. If a Trafilatura upgrade or a change to the
    # feature set moves these, the threshold in FR-105 needs re-deriving rather than the
    # test needing relaxing.
    near = hamming_distance(simhash(SYNDICATED_A), simhash(SYNDICATED_B))
    far = hamming_distance(simhash(SYNDICATED_A), simhash(DIFFERENT))

    assert near <= NEAR_DUPLICATE_MAX_DISTANCE
    assert far > NEAR_DUPLICATE_MAX_DISTANCE * 3


def test_a_near_duplicate_names_the_document_it_repeats():
    # "Dropped as a duplicate" is unauditable on its own; the original has to be nameable.
    index = index_with(("https://a.example/rbi", SYNDICATED_A, NOW))

    hit = index.find_near_duplicate(simhash(SYNDICATED_B), NOW)

    assert hit.doc_id == url_fingerprint("https://a.example/rbi")


# ── the 7-day window ──────────────────────────────────────────────────────────


def test_a_duplicate_older_than_the_window_is_not_matched():
    old = NOW - timedelta(days=DEDUP_WINDOW_DAYS + 1)
    index = index_with(("https://a.example/rbi", SYNDICATED_A, old))

    assert index.find_near_duplicate(simhash(SYNDICATED_B), NOW) is None


def test_a_duplicate_inside_the_window_is_matched():
    recent = NOW - timedelta(days=DEDUP_WINDOW_DAYS - 1)
    index = index_with(("https://a.example/rbi", SYNDICATED_A, recent))

    assert index.find_near_duplicate(simhash(SYNDICATED_B), NOW) is not None


def test_pruning_drops_only_what_is_outside_the_window():
    index = index_with(
        ("https://a.example/old", SYNDICATED_A, NOW - timedelta(days=30)),
        ("https://a.example/new", DIFFERENT, NOW),
    )

    removed = index.prune(NOW)

    assert removed == 1
    assert len(index) == 1


# ── the exact tier ────────────────────────────────────────────────────────────


def test_the_same_url_inside_the_window_is_seen_without_hashing_anything():
    index = index_with(("https://a.example/rbi", SYNDICATED_A, NOW))

    assert index.seen_url("https://a.example/rbi", NOW) is not None
    assert index.seen_url("https://a.example/other", NOW) is None


def test_the_same_url_outside_the_window_is_not_seen():
    index = index_with(("https://a.example/rbi", SYNDICATED_A, NOW - timedelta(days=10)))

    assert index.seen_url("https://a.example/rbi", NOW) is None


def test_the_document_id_is_the_url_fingerprint_so_disk_and_index_cannot_drift():
    assert url_fingerprint("https://a.example/rbi") == url_fingerprint(" https://a.example/rbi ")
    assert url_fingerprint("https://a.example/rbi") != url_fingerprint("https://a.example/x")


# ── persistence ───────────────────────────────────────────────────────────────


def test_the_window_survives_a_restart(tmp_path):
    path = tmp_path / "dedup" / "seen.jsonl"
    index_with(("https://a.example/rbi", SYNDICATED_A, NOW)).save(path)

    reloaded = NearDuplicateIndex.load(path)

    assert len(reloaded) == 1
    assert reloaded.find_near_duplicate(simhash(SYNDICATED_B), NOW) is not None


def test_loading_a_window_that_was_never_written_starts_empty():
    assert len(NearDuplicateIndex.load("/nonexistent/seen.jsonl")) == 0
