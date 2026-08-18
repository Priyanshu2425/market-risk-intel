"""Near-duplicate detection (FR-105).

CONTEXT.md is precise about what this is: a **near-duplicate** is a document whose content
substantially repeats one seen in the last 7 days — typically syndicated wire copy — and
it is a **hard drop before enrichment**. It is not **novelty**, which is a continuous score
computed downstream on documents that survived this stage. Nothing here returns a score
that later code could be tempted to threshold differently.

Two tiers, cheapest first:

1. **Exact.** The same URL seen inside the window is the same document. No hashing needed.
2. **Near.** 64-bit SimHash over word shingles of the *extracted markdown*, matched at
   Hamming distance <= 3 against everything in the window.

Working on the markdown rather than the HTML matters: two sites running the same wire
story wrap it in entirely different navigation, and boilerplate is exactly what SimHash is
worst at ignoring. Trafilatura has already removed it by the time we get here.

The window is walltime over **observed at** — publication time where parseable, else fetch
time — so a backfill of true-dated documents dedupes against its own neighbourhood rather
than against whatever happened to be loaded on the same afternoon.

## Why tokens weighted by frequency, and not shingles

FR-105 fixes the threshold at Hamming distance <= 3 over 64 bits, and that number is only
meaningful against the feature set Charikar's construction assumes: **tokens weighted by
term frequency**. Measured on the fixture pair in `tests/test_dedup.py` — one wire story
published by two sites, different headline, different chrome:

| features | syndicated pair | two unrelated stories |
|---|---|---|
| tokens, tf-weighted | **1–4 bits** | 17–21 bits |
| 4-word shingles, unweighted | 8–10 bits | 29–34 bits |

Unweighted shingles put the syndicated pair *above* the FR-105 threshold, so with them the
rule would silently never fire. Weighted tokens leave a wide gap either side of 3. The
cost of the choice is that this hash is word-order blind, which for news is acceptable —
two documents with the same words in a different order are the same story.

The threshold is strict on purpose. A heavy rewrite — an analyst summarising a release in
their own words — clears 3 bits and is admitted as a distinct document. That is correct
for a **near-duplicate** as CONTEXT.md defines it; how *similar* a surviving document is
to the last 7 days is **novelty**, and novelty is a different instrument downstream.

Measured against the 12 documents pulled from RBI and the Bank of Canada on 2026-08-14,
the closest pairs in the real corpus are:

| pair | distance | verdict |
|---|---|---|
| two RBI penalty orders, same template, different entity | 6 | kept |
| two Bank of Canada rate decisions, June and July, identical headline | 7 | kept |
| median over all pairs | 22 | kept |

So the live headroom either side of 3 is 2 bits below and 6 above. That is real but not
generous, and it is the number to re-derive rather than the test to relax if a Trafilatura
upgrade moves it. The direction of the risk is deliberate: a missed duplicate inflates a
signal count, a false one deletes a rate decision.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

SIMHASH_BITS = 64
SIMHASH_MASK = (1 << SIMHASH_BITS) - 1

# FR-105. See the module docstring for the measurements behind this number.
NEAR_DUPLICATE_MAX_DISTANCE = 3

DEDUP_WINDOW_DAYS = 7

# Feature width in words. 1 = tokens, which is what the threshold above is calibrated for.
FEATURE_WORDS = 1

_WORD = re.compile(r"[a-z0-9]+")


def normalise(text: str) -> list[str]:
    """Lowercase alphanumeric words. Punctuation, markdown syntax and casing are noise
    for this purpose; a wire story re-headlined is still the same story."""
    return _WORD.findall(text.lower())


def features(text: str, width: int = FEATURE_WORDS) -> Counter[str]:
    """The weighted feature set: each feature mapped to how often it occurs.

    Frequency weighting is what makes a swapped headline cheap. A 900-word release is
    carried by the words it repeats, and the twenty words of chrome around it move a
    handful of bit-sums rather than a fifth of them.
    """
    words = normalise(text)
    if not words:
        return Counter()
    if width <= 1:
        return Counter(words)
    if len(words) < width:
        return Counter([" ".join(words)])
    return Counter(" ".join(words[i : i + width]) for i in range(len(words) - width + 1))


def _feature_hash(feature: str) -> int:
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "big")


def simhash(text: str, *, width: int = FEATURE_WORDS) -> int:
    """64-bit SimHash of `text`. Empty text hashes to 0."""
    counts = features(text, width)
    if not counts:
        return 0

    weights = [0] * SIMHASH_BITS
    for feature, weight in counts.items():
        value = _feature_hash(feature)
        for bit in range(SIMHASH_BITS):
            if value >> bit & 1:
                weights[bit] += weight
            else:
                weights[bit] -= weight

    result = 0
    for bit in range(SIMHASH_BITS):
        if weights[bit] > 0:
            result |= 1 << bit
    return result


def hamming_distance(left: int, right: int) -> int:
    return ((left ^ right) & SIMHASH_MASK).bit_count()


def url_fingerprint(url: str) -> str:
    """Stable id for a URL. Also the document id used by the store, so the exact-dedup
    tier and the on-disk layout cannot drift apart."""
    return hashlib.sha256(url.strip().encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class SeenDocument:
    doc_id: str
    url: str
    simhash: int
    observed_at: datetime
    source_id: str = ""


@dataclass
class NearDuplicateIndex:
    """Everything admitted in the last `window_days`, for both dedup tiers.

    Linear scan. At this project's volume — thousands of documents over seven days — a
    banded LSH index would be more code defending less time than it costs.
    """

    window_days: int = DEDUP_WINDOW_DAYS
    max_distance: int = NEAR_DUPLICATE_MAX_DISTANCE
    _entries: list[SeenDocument] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self._entries is None:
            self._entries = []

    # ── window ────────────────────────────────────────────────────────────────

    def _in_window(self, entry: SeenDocument, now: datetime) -> bool:
        return abs(now - entry.observed_at) <= timedelta(days=self.window_days)

    def prune(self, now: datetime) -> int:
        """Drop entries outside the window. Returns how many were removed."""
        keep = [e for e in self._entries if self._in_window(e, now)]
        removed = len(self._entries) - len(keep)
        self._entries = keep
        return removed

    def __len__(self) -> int:
        return len(self._entries)

    # ── tier 1: exact ─────────────────────────────────────────────────────────

    def seen_url(self, url: str, now: datetime) -> SeenDocument | None:
        fingerprint = url_fingerprint(url)
        for entry in self._entries:
            if entry.doc_id == fingerprint and self._in_window(entry, now):
                return entry
        return None

    # ── tier 2: near ──────────────────────────────────────────────────────────

    def find_near_duplicate(self, value: int, now: datetime) -> SeenDocument | None:
        """The first document in the window within `max_distance` bits, or None.

        Returns the document it duplicates rather than a bool, because the drop is worth
        logging with its original — "dropped as a duplicate" is unauditable on its own.
        """
        for entry in self._entries:
            if not self._in_window(entry, now):
                continue
            if hamming_distance(entry.simhash, value) <= self.max_distance:
                return entry
        return None

    def add(
        self,
        *,
        doc_id: str,
        url: str,
        simhash_value: int,
        observed_at: datetime,
        source_id: str = "",
    ) -> SeenDocument:
        entry = SeenDocument(
            doc_id=doc_id,
            url=url,
            simhash=simhash_value,
            observed_at=observed_at,
            source_id=source_id,
        )
        self._entries.append(entry)
        return entry

    # ── persistence ───────────────────────────────────────────────────────────

    def to_jsonl(self) -> str:
        return "".join(
            json.dumps(
                {
                    "doc_id": e.doc_id,
                    "url": e.url,
                    "simhash": e.simhash,
                    "observed_at": e.observed_at.isoformat(),
                    "source_id": e.source_id,
                }
            )
            + "\n"
            for e in self._entries
        )

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_jsonl(), encoding="utf-8")

    @classmethod
    def load(
        cls,
        path: str | Path,
        *,
        window_days: int = DEDUP_WINDOW_DAYS,
        max_distance: int = NEAR_DUPLICATE_MAX_DISTANCE,
    ) -> NearDuplicateIndex:
        index = cls(window_days=window_days, max_distance=max_distance)
        path = Path(path)
        if not path.exists():
            return index
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            index.add(
                doc_id=row["doc_id"],
                url=row["url"],
                simhash_value=int(row["simhash"]),
                observed_at=datetime.fromisoformat(row["observed_at"]),
                source_id=row.get("source_id", ""),
            )
        return index
