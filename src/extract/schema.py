"""The validated shape of one extraction — the Pydantic mirror of `prompts/signal_extraction_v1.md`.

The prompt and this file are one decision in two places. If a field moves here, the
prompt is wrong until it moves there too, and the prompt version changes.

Three things this schema is load-bearing for:

1. **The taxonomy is closed.** `RiskCode` is an enum, so a free-text risk label is a
   validation error, not a row. CONTEXT.md: "a closed set is what makes the output
   trendable". PRD-001 FR-200 says the same.
2. **Sentiment is a vector, never a scalar.** `Dimensions` has six independent axes each
   bounded to [-1, 1]. There is deliberately no single `sentiment` field to reach for.
   (PRD-001's `signals.overall_tone` column is a downstream aggregate, not something the
   model is asked for, and is not in this schema.)
3. **Materiality and confidence are two different questions** and are kept
   apart in the field docs, because CONTEXT.md flags confidence-vs-materiality as the
   ambiguity this project routinely gets wrong. Materiality is about the world;
   confidence is about the model.

**One document yields at most one signal** (CONTEXT.md, *Signal*). `parse_signal` enforces
that at the JSON boundary: a top-level array is rejected rather than silently reduced to
its first element.

Evidence spans are only *shape*-checked here — present, non-blank. Whether a span is
genuinely in the document is not a schema question; it is verification, it happens after
parsing, and it lives behind `src/verify/evidence.py`.
"""

from __future__ import annotations

import json
from enum import Enum
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

__all__ = [
    "RISK_CODES",
    "Dimensions",
    "Horizon",
    "RiskCode",
    "RiskLabel",
    "SchemaError",
    "Severity",
    "SignalExtraction",
    "parse_signal",
]


class RiskCode(str, Enum):
    """The fixed 18-item taxonomy.

    Verbatim from PRD-001 §8.2 (FR-200). Nothing here was invented; nothing here may be
    added without a new `prompt_version`, because FR-202 forbids relabelling history in
    place.
    """

    CREDIT_DETERIORATION = "CREDIT_DETERIORATION"
    LIQUIDITY_STRESS = "LIQUIDITY_STRESS"
    RATE_SHOCK = "RATE_SHOCK"
    INFLATION_SURPRISE = "INFLATION_SURPRISE"
    CURRENCY_PRESSURE = "CURRENCY_PRESSURE"
    SOVEREIGN_RISK = "SOVEREIGN_RISK"
    BANKING_SECTOR_STRESS = "BANKING_SECTOR_STRESS"
    REGULATORY_TIGHTENING = "REGULATORY_TIGHTENING"
    REGULATORY_EASING = "REGULATORY_EASING"
    SUPPLY_CHAIN_DISRUPTION = "SUPPLY_CHAIN_DISRUPTION"
    COMMODITY_SHOCK = "COMMODITY_SHOCK"
    GEOPOLITICAL_ESCALATION = "GEOPOLITICAL_ESCALATION"
    DEMAND_CONTRACTION = "DEMAND_CONTRACTION"
    ASSET_BUBBLE = "ASSET_BUBBLE"
    DEFAULT_EVENT = "DEFAULT_EVENT"
    CONTAGION_RISK = "CONTAGION_RISK"
    POLICY_UNCERTAINTY = "POLICY_UNCERTAINTY"
    LABOUR_MARKET_STRESS = "LABOUR_MARKET_STRESS"


#: The taxonomy as strings, in PRD order. Handy for rendering the prompt and for asserting
#: that the prompt and the schema still agree.
RISK_CODES: tuple[str, ...] = tuple(c.value for c in RiskCode)


class Severity(str, Enum):
    """How bad the risk is **in the world**. Not how sure the model is (that is confidence)."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Horizon(str, Enum):
    """When the risk bites. PRD-001 `signal_risks.horizon`."""

    IMMEDIATE = "immediate"
    NEAR_TERM = "near_term"
    STRUCTURAL = "structural"


#: A sentiment axis: [-1, 1]. Negative is the risk-adverse direction on every axis.
Score = Annotated[float, Field(ge=-1.0, le=1.0)]

#: A [0, 1] quantity — materiality, novelty, confidence.
UnitScore = Annotated[float, Field(ge=0.0, le=1.0)]


class Dimensions(BaseModel):
    """Sentiment across the six macro **dimensions**, each in [-1, 1].

    All six are required. An axis the document is silent on is `0.0`, which is a
    statement ("this document says nothing about credit"), not a missing value.

    There is no scalar sentiment here and there must never be one: CONTEXT.md is explicit
    that collapsing the vector discards exactly the distinctions an analyst needs.
    """

    model_config = ConfigDict(extra="forbid")

    inflation: Score
    growth: Score
    liquidity: Score
    credit: Score
    policy: Score
    geopolitical: Score

    def as_columns(self) -> dict[str, float]:
        """Map to the `s_*` columns of PRD-001's `signals` table."""
        return {f"s_{k}": v for k, v in self.model_dump().items()}


class RiskLabel(BaseModel):
    """A **risk code** plus its attributes — severity, horizon, confidence, evidence.

    CONTEXT.md keeps these apart: the bare code is taxonomy membership, this whole object
    is the *risk label*. FR-201 makes all four attributes mandatory, `evidence` included.
    """

    model_config = ConfigDict(extra="forbid")

    risk_code: RiskCode
    severity: Severity
    horizon: Horizon
    #: Confidence in **this label** — about the model, not about the world.
    confidence: UnitScore
    #: The **evidence span**: a verbatim quote from the source document.
    #:
    #: Required and non-blank. Only shape is checked here. Whether the span actually
    #: occurs in the document is decided later by `src/verify/evidence.py`, and a span
    #: that fails there takes this label with it (ADR-0003).
    evidence: str = Field(min_length=1)

    @field_validator("evidence")
    @classmethod
    def _evidence_is_not_blank(cls, v: str) -> str:
        # Whitespace-only is a missing span wearing a disguise. Note that the span is NOT
        # stripped or otherwise cleaned: normalisation is verification's job, and editing
        # the model's span here would be editing evidence.
        if not v.strip():
            raise ValueError("evidence span is blank")
        return v


class SignalExtraction(BaseModel):
    """One **signal** — everything the model is asked to produce for one document.

    Exactly one of these per document, or none.
    """

    model_config = ConfigDict(extra="forbid")

    dimensions: Dimensions
    #: Zero or more risk labels. Empty is a legitimate, common answer: most documents
    #: carry no material risk, and an empty list beats an invented label.
    risks: list[RiskLabel] = Field(default_factory=list)
    #: How much the **market** should care. About the world.
    #: A trivial press release from a trusted source is low materiality and can still be
    #: high confidence — see CONTEXT.md "Flagged ambiguities".
    materiality: UnitScore
    # NO `novelty` FIELD, DELIBERATELY.
    #
    # CONTEXT.md defines **novelty** as how different a document is from the prior 7
    # days, derived from embedding similarity. A model reading ONE document in isolation
    # cannot compute that. Prompt v3 asked for it anyway and the pipeline was to
    # overwrite it with the embedding-derived value — making it a write-only field
    # wearing a reserved name.
    #
    # Removed in v4 rather than renamed: an estimate that is always overwritten has no
    # downstream value, and a field called `novelty` that is not novelty would
    # eventually be trended as though it were. Same rule as materiality vs confidence
    # below, and the same rule that keeps a recency band from being called a churn
    # probability in the sibling project.
    #
    # `novelty` returns as a real field when the embedding stage computes it.
    #: How sure the model is of its own reading. About the model.
    #: FR-304 escalates below 0.65.
    confidence: UnitScore
    #: <= 60 words (prompt-enforced); non-blank (schema-enforced).
    summary: str = Field(min_length=1)

    @field_validator("summary")
    @classmethod
    def _summary_is_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("summary is blank")
        return v

    @model_validator(mode="after")
    def _risk_codes_are_unique(self) -> SignalExtraction:
        # PRD-001 makes (signal_id, risk_code) the primary key of `signal_risks`, so the
        # same code twice is unstorable. Raising sends it through the one repair retry
        # rather than silently picking a winner — quietly discarding one of two
        # differently-scored labels is a judgement the pipeline should not make on its own.
        seen = [r.risk_code.value for r in self.risks]
        dupes = sorted({c for c in seen if seen.count(c) > 1})
        if dupes:
            raise ValueError(f"duplicate risk_code(s): {', '.join(dupes)}")
        return self

    def with_risks(self, risks: list[RiskLabel]) -> SignalExtraction:
        """A copy carrying only `risks` — how verification removes fabricated labels.

        Used after evidence verification to drop the labels whose spans did not check
        out, leaving the rest of the signal (dimensions, materiality, summary) intact.
        """
        return self.model_copy(update={"risks": risks})


class SchemaError(ValueError):
    """The model's output could not become a `SignalExtraction`.

    Carries `errors` — the human-readable reasons, which get fed back verbatim in the one
    repair attempt and preserved in the dead letter.
    """

    def __init__(self, reason: str, errors: list[str]):
        super().__init__(reason)
        self.reason = reason
        self.errors = errors

    def as_text(self) -> str:
        return "\n".join(f"- {e}" for e in self.errors)


def _format_validation_error(exc: ValidationError) -> list[str]:
    out = []
    for err in exc.errors():
        loc = ".".join(str(p) for p in err["loc"]) or "(root)"
        out.append(f"{loc}: {err['msg']}")
    return out


def parse_signal(raw: str | bytes | dict[str, Any]) -> SignalExtraction:
    """Turn a model's raw output into a validated signal, or raise `SchemaError`.

    Rejects a top-level JSON array outright: one document yields **at most one** signal,
    and taking `[0]` of a list would quietly discard the model's other answers and hide
    the fact that it misunderstood the task.
    """
    if isinstance(raw, dict):
        payload: Any = raw
    else:
        text = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            raise SchemaError(
                "malformed_json",
                [f"output is not valid JSON: {exc.msg} (line {exc.lineno}, col {exc.colno})"],
            ) from exc

    if isinstance(payload, list):
        raise SchemaError(
            "not_a_single_object",
            [
                (
                    f"(root): expected one JSON object, got an array of {len(payload)}. "
                    "One document yields at most one signal."
                )
            ],
        )
    if not isinstance(payload, dict):
        raise SchemaError(
            "not_a_single_object",
            [f"(root): expected a JSON object, got {type(payload).__name__}"],
        )

    try:
        return SignalExtraction.model_validate(payload)
    except ValidationError as exc:
        raise SchemaError("schema_invalid", _format_validation_error(exc)) from exc
