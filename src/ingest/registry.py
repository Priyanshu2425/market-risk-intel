"""The source registry — which publishers this system is allowed to fetch, how often,
and how much its output is trusted.

Curated by hand and never discovered autonomously (see CONTEXT.md, "Source"). The file
lives at config/sources.toml; TOML rather than YAML so that reading it needs nothing
outside the standard library.

Two rules here are load-bearing rather than cosmetic:

* `robots_ok = false` forces `enabled = false`. FR-103 says disallowed paths are skipped
  and logged, never silently retried — a row asserting both "robots forbids this" and
  "fetch it hourly" is the exact mistake that produces an impolite crawler.
* central banks and regulators must carry `trust_weight >= 0.9`. FR-304 escalates on that
  threshold, so a tier-1 source below it quietly opts itself out of the frontier model.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

SourceKind = Literal["rss", "sitemap", "listing_page", "single_page"]
SourceCategory = Literal["central_bank", "regulator", "news", "research", "filing"]

# Sources whose word is treated as authoritative, and which FR-304 always escalates.
TIER_ONE_CATEGORIES = frozenset({"central_bank", "regulator"})
TIER_ONE_MIN_TRUST = 0.90


class RegistryError(Exception):
    """The registry file is malformed. Always fatal — there is no partial load."""


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(min_length=3, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    name: str = Field(min_length=3)
    url: str = Field(pattern=r"^https?://")
    kind: SourceKind
    category: SourceCategory
    region: list[str] = Field(min_length=1)
    cadence_minutes: int = Field(ge=5, le=10_080)
    trust_weight: float = Field(ge=0.0, le=1.0)

    # Compliance fields. Recorded per row on purpose: a side document goes stale and
    # nobody notices, a required column does not.
    robots_ok: bool
    tos_url: str = Field(pattern=r"^https?://")

    enabled: bool = True
    notes: str = ""

    @model_validator(mode="after")
    def _check_invariants(self) -> Source:
        if not self.robots_ok and self.enabled:
            raise ValueError(
                f"{self.id}: robots_ok is false, so enabled must be false — "
                "a disallowed source is never fetched"
            )
        if self.category in TIER_ONE_CATEGORIES and self.trust_weight < TIER_ONE_MIN_TRUST:
            raise ValueError(
                f"{self.id}: {self.category} sources need trust_weight >= "
                f"{TIER_ONE_MIN_TRUST} (FR-304 escalation threshold), got {self.trust_weight}"
            )
        return self


def parse_registry(text: str) -> list[Source]:
    """Parse and validate registry TOML. Raises RegistryError on anything wrong."""
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise RegistryError(f"registry is not valid TOML: {exc}") from exc

    rows = raw.get("source", [])
    if not rows:
        raise RegistryError("registry contains no [[source]] rows")

    sources: list[Source] = []
    for i, row in enumerate(rows):
        try:
            sources.append(Source(**row))
        except ValidationError as exc:
            raise RegistryError(f"source #{i + 1} ({row.get('id', '?')}): {exc}") from exc

    _reject_duplicates(sources)
    return sources


def load_registry(path: str | Path) -> list[Source]:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RegistryError(f"cannot read registry at {path}: {exc}") from exc
    return parse_registry(text)


def _reject_duplicates(sources: list[Source]) -> None:
    seen_ids: set[str] = set()
    seen_urls: set[str] = set()
    for src in sources:
        if src.id in seen_ids:
            raise RegistryError(f"duplicate id: {src.id}")
        if src.url in seen_urls:
            raise RegistryError(f"duplicate url: {src.url} (id {src.id})")
        seen_ids.add(src.id)
        seen_urls.add(src.url)
