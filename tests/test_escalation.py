"""Tests for the escalation policy.

Escalation stayed in this project when the matching rule was extracted into
`citation-firewall`: the library reports a rate and has no opinion about what a bad rate
should cost. These tests run the policy against real verification results, so the
threshold is checked against the number the pipeline will actually hand it.
"""

from __future__ import annotations

import pytest

from src.extract.escalation import ESCALATION_DROP_RATE, should_escalate
from src.verify.evidence import VerificationResult, verify_labels

RBI = (
    "The Reserve Bank of India today announced that system liquidity remained in "
    "deficit through the fortnight, with the weighted average call rate trading above "
    "the repo rate. The MPC noted that inflationary pressures from food prices have "
    "not abated, and signalled that a further tightening of policy rates cannot be "
    "ruled out."
)


def test_threshold_is_forty_percent():
    """Stated here so a change to the number cannot be silent."""
    assert ESCALATION_DROP_RATE == 0.40


def test_one_bad_span_does_not_escalate():
    """A single fabrication is noise. 33% dropped is under the bar."""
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
    assert r.drop_rate == pytest.approx(1 / 3)
    assert not should_escalate(r)


def test_escalation_fires_on_heavy_fabrication():
    """Losing 67% means the model misread the document, not one sentence of it."""
    labels = [
        {"risk_code": "A", "evidence": "this sentence appears nowhere in the source text"},
        {"risk_code": "B", "evidence": "neither does this one, which is also long enough"},
        {"risk_code": "C", "evidence": "inflationary pressures from food prices have not abated"},
    ]
    r = verify_labels(labels, RBI)
    assert r.drop_rate == pytest.approx(2 / 3)
    assert should_escalate(r)


def test_exactly_at_the_threshold_does_not_escalate():
    """The bar is strictly greater than 0.40, so a 40% drop stays put."""
    r = VerificationResult(kept=[{}, {}, {}], dropped=[{}, {}], n_total=5)
    assert r.drop_rate == pytest.approx(0.40)
    assert not should_escalate(r)


def test_a_document_with_no_labels_does_not_escalate():
    """No labels means no fabrication rate to read, not a failed extraction."""
    r = verify_labels([], RBI)
    assert r.verification_rate == 1.0
    assert not should_escalate(r)
