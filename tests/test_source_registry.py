"""The source registry is hand-curated config. These tests are what stops a typo in
config/sources.toml from becoming a crawler that fetches something it should not."""

from __future__ import annotations

import pytest

from src.ingest.registry import RegistryError, load_registry

VALID_ROW = """
[[source]]
id = "rbi-press-releases"
name = "RBI Press Releases"
url = "https://www.rbi.org.in/pressreleases_rss.xml"
kind = "rss"
category = "central_bank"
region = ["IN"]
cadence_minutes = 30
trust_weight = 1.0
robots_ok = true
tos_url = "https://www.rbi.org.in/Scripts/Disclaimer.aspx"
"""


def write(tmp_path, text: str):
    path = tmp_path / "sources.toml"
    path.write_text(text)
    return path


def test_loads_a_source_row(tmp_path):
    sources = load_registry(write(tmp_path, VALID_ROW))

    assert len(sources) == 1
    src = sources[0]
    assert src.id == "rbi-press-releases"
    assert src.kind == "rss"
    assert src.region == ["IN"]
    assert src.trust_weight == 1.0


def test_duplicate_url_is_rejected(tmp_path):
    doubled = VALID_ROW + VALID_ROW.replace('id = "rbi-press-releases"', 'id = "rbi-again"')

    with pytest.raises(RegistryError, match="duplicate url"):
        load_registry(write(tmp_path, doubled))


def test_duplicate_id_is_rejected(tmp_path):
    doubled = VALID_ROW + VALID_ROW.replace("pressreleases_rss.xml", "notifications_rss.xml")

    with pytest.raises(RegistryError, match="duplicate id"):
        load_registry(write(tmp_path, doubled))


def test_free_text_category_is_rejected(tmp_path):
    # The categories are a closed set for the same reason risk codes are: an open set
    # is not aggregatable.
    bad = VALID_ROW.replace('category = "central_bank"', 'category = "centralbank"')

    with pytest.raises(RegistryError, match="category"):
        load_registry(write(tmp_path, bad))


def test_trust_weight_above_one_is_rejected(tmp_path):
    bad = VALID_ROW.replace("trust_weight = 1.0", "trust_weight = 1.5")

    with pytest.raises(RegistryError, match="trust_weight"):
        load_registry(write(tmp_path, bad))


def test_source_without_tos_url_is_rejected(tmp_path):
    # PRD data plan §2.3: the ToS lives in the registry row, not a side document.
    bad = "\n".join(line for line in VALID_ROW.splitlines() if not line.startswith("tos_url"))

    with pytest.raises(RegistryError, match="tos_url"):
        load_registry(write(tmp_path, bad))


def test_source_disallowed_by_robots_cannot_be_enabled(tmp_path):
    # FR-103. A row that says "robots forbids this" and "fetch it every 30 minutes" is
    # a contradiction, and the registry is the only place left to catch it.
    bad = VALID_ROW.replace("robots_ok = true", "robots_ok = false\nenabled = true")

    with pytest.raises(RegistryError, match="robots_ok"):
        load_registry(write(tmp_path, bad))


def test_robots_disallowed_source_loads_when_disabled(tmp_path):
    ok = VALID_ROW.replace("robots_ok = true", "robots_ok = false\nenabled = false")

    sources = load_registry(write(tmp_path, ok))

    assert sources[0].enabled is False


def test_central_bank_below_tier_one_trust_is_rejected(tmp_path):
    # FR-304 routes every source at trust_weight >= 0.9 to the frontier model. A central
    # bank sitting below that silently opts itself out of the escalation policy.
    bad = VALID_ROW.replace("trust_weight = 1.0", "trust_weight = 0.5")

    with pytest.raises(RegistryError, match="trust_weight"):
        load_registry(write(tmp_path, bad))


def test_enabled_defaults_to_true(tmp_path):
    assert load_registry(write(tmp_path, VALID_ROW))[0].enabled is True
