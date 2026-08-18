"""Tests for the extraction schema — the closed taxonomy and the bounded scores.

The schema is the enforcement point for two commitments that are easy to state and easy
to lose: the risk taxonomy is a **closed set**, and **sentiment is a vector**. Both are
guarded here rather than trusted to the prompt, because a prompt is a request and a
schema is a rule.

What is deliberately NOT tested here: whether an evidence span is genuinely in the
document. That is verification (`tests/test_evidence_verification.py`), it happens after
parsing, and keeping the two apart is what stops "the schema passed" from being mistaken
for "the quote is real".
"""

from __future__ import annotations

import pytest

from src.extract.schema import (
    RISK_CODES,
    Dimensions,
    RiskCode,
    RiskLabel,
    SchemaError,
    SignalExtraction,
    parse_signal,
)

VALID = {
    "dimensions": {
        "inflation": -0.6,
        "growth": -0.2,
        "liquidity": -0.8,
        "credit": 0.0,
        "policy": -0.4,
        "geopolitical": 0.0,
    },
    "risks": [
        {
            "risk_code": "LIQUIDITY_STRESS",
            "severity": "high",
            "horizon": "immediate",
            "confidence": 0.82,
            "evidence": "system liquidity remained in deficit through the fortnight",
        }
    ],
    "materiality": 0.75,
    
    "confidence": 0.8,
    "summary": "Liquidity remained in deficit through the fortnight.",
}


def _signal(**overrides) -> dict:
    return {**VALID, **overrides}


# ---- the closed taxonomy ------------------------------------------------------------


def test_taxonomy_has_exactly_the_eighteen_prd_codes():
    """PRD-001 §8.2 (FR-200), reproduced verbatim. Pinned so a code cannot be added,
    renamed or dropped without this test failing and a new prompt version being cut."""
    assert set(RISK_CODES) == {
        "CREDIT_DETERIORATION",
        "LIQUIDITY_STRESS",
        "RATE_SHOCK",
        "INFLATION_SURPRISE",
        "CURRENCY_PRESSURE",
        "SOVEREIGN_RISK",
        "BANKING_SECTOR_STRESS",
        "REGULATORY_TIGHTENING",
        "REGULATORY_EASING",
        "SUPPLY_CHAIN_DISRUPTION",
        "COMMODITY_SHOCK",
        "GEOPOLITICAL_ESCALATION",
        "DEMAND_CONTRACTION",
        "ASSET_BUBBLE",
        "DEFAULT_EVENT",
        "CONTAGION_RISK",
        "POLICY_UNCERTAINTY",
        "LABOUR_MARKET_STRESS",
    }
    assert len(RISK_CODES) == 18


def test_free_text_risk_code_is_rejected():
    """The whole point of a closed set. A plausible-sounding label is still not a code."""
    bad = _signal(
        risks=[{**VALID["risks"][0], "risk_code": "RBI liquidity squeeze"}]
    )
    with pytest.raises(SchemaError) as exc:
        parse_signal(bad)
    assert exc.value.reason == "schema_invalid"
    assert any("risk_code" in e for e in exc.value.errors)


def test_near_miss_risk_code_is_rejected():
    """`LIQUIDITY_RISK` is not `LIQUIDITY_STRESS`. Close is not a member."""
    bad = _signal(risks=[{**VALID["risks"][0], "risk_code": "LIQUIDITY_RISK"}])
    with pytest.raises(SchemaError):
        parse_signal(bad)


def test_lowercase_risk_code_is_rejected():
    with pytest.raises(SchemaError):
        parse_signal(_signal(risks=[{**VALID["risks"][0], "risk_code": "liquidity_stress"}]))


def test_duplicate_risk_codes_are_rejected():
    """(signal_id, risk_code) is the primary key of PRD-001's `signal_risks`, so the same
    code twice is unstorable. It goes through the repair retry rather than the pipeline
    silently picking one of two differently-scored labels."""
    dupe = {**VALID["risks"][0], "severity": "low"}
    with pytest.raises(SchemaError) as exc:
        parse_signal(_signal(risks=[VALID["risks"][0], dupe]))
    assert any("duplicate" in e for e in exc.value.errors)


# ---- sentiment is a bounded vector --------------------------------------------------


def test_dimension_above_one_is_rejected():
    bad = _signal(dimensions={**VALID["dimensions"], "inflation": 1.4})
    with pytest.raises(SchemaError) as exc:
        parse_signal(bad)
    assert any("inflation" in e for e in exc.value.errors)


def test_dimension_below_minus_one_is_rejected():
    with pytest.raises(SchemaError):
        parse_signal(_signal(dimensions={**VALID["dimensions"], "liquidity": -3.0}))


def test_all_six_dimensions_are_required():
    """Sentiment is a vector across six axes, never a scalar — so five is not a signal.
    A silent axis is 0.0, which is a statement, not an absent field."""
    for axis in ("inflation", "growth", "liquidity", "credit", "policy", "geopolitical"):
        partial = {k: v for k, v in VALID["dimensions"].items() if k != axis}
        with pytest.raises(SchemaError) as exc:
            parse_signal(_signal(dimensions=partial))
        assert any(axis in e for e in exc.value.errors)


def test_a_scalar_sentiment_field_cannot_sneak_in():
    """`extra="forbid"` means nobody gets to add `sentiment: -0.7` and have it stored."""
    with pytest.raises(SchemaError):
        parse_signal(_signal(sentiment=-0.7))


def test_dimensions_map_to_the_signals_table_columns():
    d = Dimensions(**VALID["dimensions"])
    assert d.as_columns()["s_liquidity"] == pytest.approx(-0.8)


# ---- evidence is mandatory ----------------------------------------------------------


def test_missing_evidence_span_is_rejected():
    """FR-201: the evidence span is mandatory. A label with no quote is not a label."""
    naked = {k: v for k, v in VALID["risks"][0].items() if k != "evidence"}
    with pytest.raises(SchemaError) as exc:
        parse_signal(_signal(risks=[naked]))
    assert any("evidence" in e for e in exc.value.errors)


def test_empty_and_whitespace_evidence_are_rejected():
    for blank in ("", "   ", "\n\t "):
        with pytest.raises(SchemaError):
            parse_signal(_signal(risks=[{**VALID["risks"][0], "evidence": blank}]))


def test_evidence_is_stored_exactly_as_the_model_wrote_it():
    """The schema must not strip, collapse or otherwise tidy a span. Normalisation is
    verification's job, and editing the model's quote here would be editing evidence."""
    messy = "  system liquidity remained in deficit through the fortnight  "
    signal = parse_signal(_signal(risks=[{**VALID["risks"][0], "evidence": messy}]))
    assert signal.risks[0].evidence == messy


# ---- one document, at most one signal -----------------------------------------------


def test_a_json_array_of_signals_is_rejected():
    """One document yields at most one signal. Taking [0] would hide the misunderstanding."""
    import json

    with pytest.raises(SchemaError) as exc:
        parse_signal(json.dumps([VALID, VALID]))
    assert exc.value.reason == "not_a_single_object"
    assert "at most one signal" in exc.value.errors[0]


def test_malformed_json_is_reported_as_such():
    with pytest.raises(SchemaError) as exc:
        parse_signal('{"dimensions": {"inflation": 0.1,,}')
    assert exc.value.reason == "malformed_json"
    assert "not valid JSON" in exc.value.errors[0]


# ---- materiality vs confidence ------------------------------------------------------


def test_materiality_and_confidence_are_independent_fields():
    """CONTEXT.md flags this as the ambiguity this project routinely gets wrong.
    A trivial press release from a trusted source: confidently read, barely relevant."""
    signal = parse_signal(_signal(materiality=0.02, confidence=0.97, risks=[]))
    assert signal.materiality == pytest.approx(0.02)
    assert signal.confidence == pytest.approx(0.97)


def test_label_confidence_is_separate_from_signal_confidence():
    signal = parse_signal(
        _signal(confidence=0.9, risks=[{**VALID["risks"][0], "confidence": 0.3}])
    )
    assert signal.confidence == pytest.approx(0.9)
    assert signal.risks[0].confidence == pytest.approx(0.3)


def test_severity_is_about_the_world_and_is_a_closed_set():
    """Severity is not a confidence in disguise, and 'catastrophic' is not on the list."""
    with pytest.raises(SchemaError):
        parse_signal(_signal(risks=[{**VALID["risks"][0], "severity": "catastrophic"}]))
    with pytest.raises(SchemaError):
        parse_signal(_signal(risks=[{**VALID["risks"][0], "severity": 0.9}]))


@pytest.mark.parametrize("field", ["materiality", "confidence"])
def test_unit_scores_are_bounded(field):
    for bad in (-0.1, 1.5):
        with pytest.raises(SchemaError):
            parse_signal(_signal(**{field: bad}))


def test_horizon_is_a_closed_set():
    with pytest.raises(SchemaError):
        parse_signal(_signal(risks=[{**VALID["risks"][0], "horizon": "soon"}]))


# ---- the empty, valid answer --------------------------------------------------------


def test_no_risks_is_a_valid_signal():
    """Most documents carry no material risk. An empty list beats an invented label."""
    signal = parse_signal(_signal(risks=[], materiality=0.05))
    assert signal.risks == []
    assert signal.materiality == pytest.approx(0.05)


def test_missing_summary_is_rejected():
    with pytest.raises(SchemaError):
        parse_signal({k: v for k, v in VALID.items() if k != "summary"})


def test_with_risks_keeps_the_rest_of_the_signal():
    """How verification removes fabricated labels without discarding the whole reading."""
    signal = parse_signal(VALID)
    stripped = signal.with_risks([])
    assert stripped.risks == []
    assert stripped.summary == signal.summary
    assert stripped.dimensions == signal.dimensions
    assert signal.risks  # the original is untouched


def test_risk_label_round_trips_through_a_dict():
    """The client hands labels to verification as dicts and rebuilds the survivors."""
    label = RiskLabel.model_validate(VALID["risks"][0])
    assert RiskLabel.model_validate(label.model_dump(mode="json")) == label
    assert label.risk_code is RiskCode.LIQUIDITY_STRESS


def test_signal_extraction_is_constructible_directly():
    assert SignalExtraction.model_validate(VALID).materiality == pytest.approx(0.75)
