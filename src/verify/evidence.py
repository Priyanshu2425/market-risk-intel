"""Evidence-span verification — the headline metric of this project.

Every risk label an LLM emits must carry a verbatim quote from the source document
supporting it. This module checks that the quote is actually there. A label whose
evidence does not verify is DROPPED, not downgraded, and counted as a hallucination.

VERBATIM MEANS VERBATIM (see docs/adr/0003)
-------------------------------------------
Verification is exact substring containment after normalisation. Fuzzy matching was
tried and rejected: on the very first extraction run, Gemma 3 re-attributed a quote
("The MPC noted that ..." for text that actually read "The Reserve Bank of India today
announced that ...") and scored 0.944 similarity — comfortably past the 0.92 threshold
PRD-001 originally specified.

Normalisation absorbs encoding and whitespace noise from HTML extraction. It does not
absorb paraphrase.

WHERE THE RULE NOW LIVES
------------------------
The matching rule itself was extracted into `citation-firewall`, a standalone MIT
package with no financial-risk vocabulary in it, and this module is a **thin adapter**
over it. This file owns the translation and nothing else:

    citation-firewall           this module
    -----------------           -----------
    claim                  <->  risk label
    span                   <->  evidence span
    ClaimVerdict           <->  a kept label, or a dropped one carrying `_drop_reason`
    verification_rate      <->  evidence-verification rate (the headline metric)

Callers here work in risk labels and evidence spans and never see a "claim". Nothing in
this repo should import `citation_firewall` directly — route it through this module, so
the library's general vocabulary stops at this boundary.

Escalation does NOT live here. Deciding that a badly-verified document should be re-run
on a stronger model is extraction policy, not verification; see
`src/extract/escalation.py`. The library has no opinion about it either, which is why it
was left behind by the extraction.
"""

from __future__ import annotations

from dataclasses import dataclass

from citation_firewall import normalize, verify_claims
from citation_firewall import verify_span as _verify_span

__all__ = [
    "MIN_EVIDENCE_CHARS",
    "EvidenceVerdict",
    "VerificationResult",
    "normalize",
    "verify_labels",
    "verify_span",
]

#: Evidence spans shorter than this (after normalisation) are rejected as unverifiable.
#: A three-word span can be "verified" against almost any document by accident; requiring
#: length is what makes containment meaningful. Stated here rather than inherited from the
#: library's default, because it is this project's rule to defend under ADR-0003.
MIN_EVIDENCE_CHARS = 20


@dataclass(frozen=True)
class EvidenceVerdict:
    """The outcome of checking one evidence span against one source document."""

    verified: bool
    reason: str  # ok | not_found | too_short | empty
    normalized_span: str


def verify_span(
    span: str, document: str, *, normalized_document: str | None = None
) -> EvidenceVerdict:
    """Is this evidence span genuinely present in `document`?

    Pass `normalized_document` when checking many spans against one document — the
    normalisation is the expensive part, and `verify_labels` does this for you.
    """
    v = _verify_span(
        span,
        document,
        normalized_document=normalized_document,
        min_span_chars=MIN_EVIDENCE_CHARS,
    )
    return EvidenceVerdict(v.verified, v.reason, v.normalized_span)


@dataclass
class VerificationResult:
    """What survived verification for one document, and what did not."""

    kept: list[dict]
    dropped: list[dict]
    n_total: int

    @property
    def verification_rate(self) -> float:
        """Share of emitted labels whose evidence checked out. THE headline metric."""
        return len(self.kept) / self.n_total if self.n_total else 1.0

    @property
    def drop_rate(self) -> float:
        return 1.0 - self.verification_rate


def verify_labels(
    labels: list[dict], document: str, span_key: str = "evidence"
) -> VerificationResult:
    """Filter a list of risk labels down to those with genuine evidence.

    Dropped labels are returned with a `_drop_reason` (`not_found`, `too_short`,
    `empty`) rather than deleted, so the hallucination count is auditable.
    """
    report = verify_claims(
        labels, document, span_key=span_key, min_span_chars=MIN_EVIDENCE_CHARS
    )
    return VerificationResult(
        kept=[v.claim for v in report.verified],
        dropped=[{**v.claim, "_drop_reason": v.reason} for v in report.rejected],
        n_total=report.n_total,
    )
