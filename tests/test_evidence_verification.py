"""Tests for the project's headline metric.

The regression test that matters most is `test_reattributed_quote_is_rejected` — it
pins the exact failure that fuzzy matching let through on the first real run.

The matching rule now lives in `citation-firewall` and `src/verify/evidence.py` is an
adapter over it, so these tests are integration tests: they run the real dependency
through this project's own boundary. `citation-firewall` has its own copy of the
re-attribution regression test. This one is kept anyway — it protects the wiring (right
package, right arguments, right verdict reaching a risk label), which is a different
thing from protecting the algorithm, and it would not be covered by deleting it here.
"""

from __future__ import annotations

import pytest

from src.verify.evidence import normalize, verify_labels, verify_span

RBI = (
    "The Reserve Bank of India today announced that system liquidity remained in "
    "deficit through the fortnight, with the weighted average call rate trading above "
    "the repo rate. The MPC noted that inflationary pressures from food prices have "
    "not abated, and signalled that a further tightening of policy rates cannot be "
    "ruled out."
)


def test_genuine_quote_verifies():
    span = "inflationary pressures from food prices have not abated"
    assert verify_span(span, RBI).verified


def test_reattributed_quote_is_rejected():
    """THE regression test.

    Gemma 3 produced exactly this on the first run: correct sentence body, invented
    attribution. Fuzzy matching scored it 0.944 and PRD-001's 0.92 threshold passed it.
    Whether a statement came from the RBI or from the MPC changes what the signal means.
    """
    fabricated = (
        "The MPC noted that system liquidity remained in deficit through the "
        "fortnight, with the weighted average call rate trading above the repo rate."
    )
    v = verify_span(fabricated, RBI)
    assert not v.verified
    assert v.reason == "not_found"


def test_normalisation_absorbs_encoding_noise_only():
    """Smart quotes, en-dashes and nbsp must not cause a false rejection."""
    span = "system liquidity remained in deficit – through the fortnight"
    # differs from source only by an inserted dash, so it must still FAIL
    assert not verify_span(span, RBI).verified
    # same text with only encoding differences must PASS
    ok = "system liquidity  remained in   deficit through the fortnight"
    assert verify_span(ok, RBI).verified


def test_short_spans_rejected():
    """A three-word span matches half the corpus by accident."""
    v = verify_span("the repo rate", RBI)
    assert not v.verified
    assert v.reason == "too_short"


def test_empty_span_rejected():
    assert verify_span("", RBI).reason == "empty"
    assert verify_span("   ", RBI).reason == "empty"


def test_paraphrase_rejected():
    """Semantically identical, not verbatim. Must fail."""
    para = "liquidity in the system stayed in deficit over the two-week period"
    assert not verify_span(para, RBI).verified


def test_verification_rate_over_a_batch():
    labels = [
        {"risk_code": "INFLATION_SURPRISE",
         "evidence": "inflationary pressures from food prices have not abated"},
        {"risk_code": "LIQUIDITY_STRESS",
         "evidence": "The MPC noted that system liquidity remained in deficit through "
                     "the fortnight, with the weighted average call rate trading above "
                     "the repo rate."},
        {"risk_code": "RATE_SHOCK",
         "evidence": "a further tightening of policy rates cannot be ruled out"},
    ]
    r = verify_labels(labels, RBI)
    assert len(r.kept) == 2
    assert len(r.dropped) == 1
    assert r.verification_rate == pytest.approx(2 / 3)
    assert r.drop_rate == pytest.approx(1 / 3)


def test_fabricated_label_is_dropped_with_its_reason():
    """The re-attribution regression again, but at the label level.

    A dropped label keeps its own fields and gains `_drop_reason`; it is never returned
    with a quietly lowered confidence.
    """
    labels = [
        {"risk_code": "LIQUIDITY_STRESS", "severity": "high",
         "evidence": "The MPC noted that system liquidity remained in deficit through "
                     "the fortnight, with the weighted average call rate trading above "
                     "the repo rate."},
    ]
    r = verify_labels(labels, RBI)
    assert r.kept == []
    assert r.dropped[0]["risk_code"] == "LIQUIDITY_STRESS"
    assert r.dropped[0]["severity"] == "high"
    assert r.dropped[0]["_drop_reason"] == "not_found"
    assert r.verification_rate == 0.0


def test_span_key_is_this_project_s_word():
    """`evidence` is the default here, whatever the library underneath calls it."""
    labels = [{"risk_code": "X",
               "evidence": "inflationary pressures from food prices have not abated"}]
    assert len(verify_labels(labels, RBI).kept) == 1


def test_verification_runs_through_the_extracted_package():
    """The adapter really delegates — it is not a second copy of the rule.

    If `src/verify/evidence.py` ever grows its own matcher again, this fails.
    """
    import citation_firewall

    from src.verify import evidence

    assert evidence.normalize is citation_firewall.normalize
    assert evidence.MIN_EVIDENCE_CHARS == 20


def test_normalize_is_idempotent():
    assert normalize(normalize(RBI)) == normalize(RBI)
