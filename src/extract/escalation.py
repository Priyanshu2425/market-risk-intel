"""Escalation policy — when to re-run extraction on a stronger model.

**Escalation** (CONTEXT.md): re-running extraction on a frontier model when the local
model's output is low-confidence, the source is high-trust, a label is critical, or too
much evidence failed verification. This module owns the last of those four triggers; the
others land here as the signals they depend on get built.

This is POLICY, not verification. Verification answers "is this quote in the document?"
and stops. What a bad answer *costs* — a bigger model, more latency, more money — is a
product decision this project makes and could revise tomorrow. That is why it lives in
`extract/` next to the run it re-triggers, and why `citation-firewall` deliberately did
not take it during the extraction: a library that reports a rate has no business deciding
what the rate means to you.
"""

from __future__ import annotations

from src.verify.evidence import VerificationResult

__all__ = ["ESCALATION_DROP_RATE", "should_escalate"]

#: Fraction of a document's risk labels that may fail evidence verification before the
#: document is re-extracted on a stronger model. A single bad span is noise. Losing more
#: than 40% of a document's labels means the model misread the document, not one sentence
#: of it.
ESCALATION_DROP_RATE = 0.40


def should_escalate(result: VerificationResult) -> bool:
    """Did this document lose enough evidence to be worth a stronger model?

    False for a document that produced no labels at all: there is no fabrication rate to
    read, and re-running a model that found nothing is not what escalation is for.
    """
    return result.n_total > 0 and result.drop_rate > ESCALATION_DROP_RATE
