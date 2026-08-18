"""Tests for the extraction client: validation, the one repair retry, verification, DLQ.

**No test here needs Ollama running.** The transport is injected — same pattern as
`src/ingest/discover.py`'s `fetch` and `tests/test_robots.py` — so these exercise the real
policy logic against a scripted model, not a mock of the policy itself. Everything
downstream of the transport (parsing, the repair rule, evidence verification through
`src/verify/evidence.py`, escalation) is the production code path.

The two rules these tests exist to defend:

1. **Exactly one repair.** Not zero (a single malformed brace should not lose a document),
   not two (a model that cannot answer twice will not answer a third time, and unbounded
   retries hide a broken prompt behind a latency graph).
2. **A fabricated span is dropped, never repaired.** No path in this client re-asks or
   rewrites a span to make it verify. That is what would turn the headline metric into a
   number about persistence rather than about hallucination.
"""

from __future__ import annotations

import json

import pytest

from src.extract.client import (
    MAX_REPAIRS,
    PROMPT_VERSION,
    REPAIR_PROMPT_VERSION,
    ExtractionClient,
    load_prompt,
    render_extraction_prompt,
    render_repair_prompt,
)
from src.extract.dlq import DeadLetterQueue
from src.extract.schema import RISK_CODES

RBI = (
    "The Reserve Bank of India today announced that system liquidity remained in "
    "deficit through the fortnight, with the weighted average call rate trading above "
    "the repo rate. The MPC noted that inflationary pressures from food prices have "
    "not abated, and signalled that a further tightening of policy rates cannot be "
    "ruled out."
)

DIMENSIONS = {
    "inflation": -0.7,
    "growth": -0.1,
    "liquidity": -0.8,
    "credit": -0.2,
    "policy": -0.6,
    "geopolitical": 0.0,
}


def label(code: str, evidence: str, **kw) -> dict:
    return {
        "risk_code": code,
        "severity": kw.get("severity", "high"),
        "horizon": kw.get("horizon", "immediate"),
        "confidence": kw.get("confidence", 0.8),
        "evidence": evidence,
    }


def signal_json(risks: list[dict], **kw) -> str:
    return json.dumps(
        {
            "dimensions": DIMENSIONS,
            "risks": risks,
            "materiality": kw.get("materiality", 0.8),
            "confidence": kw.get("confidence", 0.85),
            "summary": kw.get("summary", "Liquidity deficit persisted; policy stays tight."),
        }
    )


class ScriptedModel:
    """A transport that returns queued responses. Records every payload it was sent."""

    def __init__(self, *responses: str, status: int = 200):
        self.responses = list(responses)
        self.status = status
        self.payloads: list[dict] = []

    def __call__(self, payload: dict) -> tuple[int, str]:
        self.payloads.append(payload)
        if not self.responses:
            raise AssertionError(
                f"model called {len(self.payloads)} times but only "
                f"{len(self.payloads) - 1} responses were scripted"
            )
        return self.status, json.dumps({"response": self.responses.pop(0), "done": True})

    @property
    def calls(self) -> int:
        return len(self.payloads)

    @property
    def prompts(self) -> list[str]:
        return [p["prompt"] for p in self.payloads]


def client(*responses: str, **kw) -> tuple[ExtractionClient, ScriptedModel]:
    model = ScriptedModel(*responses)
    return ExtractionClient(transport=model, **kw), model


# ---- the happy path -----------------------------------------------------------------


def test_valid_output_is_extracted_in_one_call():
    c, model = client(
        signal_json([label("LIQUIDITY_STRESS", "system liquidity remained in deficit")])
    )
    out = c.extract(RBI, document_id="doc-1")

    assert model.calls == 1
    assert out.n_attempts == 1
    assert out.signal is not None
    assert out.signal.risks[0].risk_code.value == "LIQUIDITY_STRESS"
    assert out.verification_rate == 1.0
    assert not out.escalate
    assert not out.dead_lettered


def test_request_is_json_mode_at_temperature_zero():
    """FR-305: temperature 0, seeded. FR-301: one structured call per document."""
    c, model = client(signal_json([]))
    c.extract(RBI)

    payload = model.payloads[0]
    assert payload["format"] == "json"
    assert payload["stream"] is False
    assert payload["options"]["temperature"] == 0
    assert payload["options"]["seed"] == 0
    assert RBI in payload["prompt"]


def test_a_document_with_no_risk_is_a_valid_extraction_not_a_failure():
    """A deliberate negative must produce an empty signal, not a dead letter."""
    c, model = client(signal_json([], materiality=0.05, summary="Routine appointment notice."))
    out = c.extract("The Bank today announced the appointment of a new Deputy Governor.")

    assert model.calls == 1
    assert out.signal is not None and out.signal.risks == []
    assert out.verification.n_total == 0
    assert out.verification_rate == 1.0  # no labels emitted, so nothing was fabricated
    assert not out.escalate


# ---- verification: drop, never repair -----------------------------------------------


def test_fabricated_span_is_dropped_and_the_rest_of_the_signal_survives():
    """The re-attribution failure, end to end through the client.

    "The MPC noted that ..." for text that reads "The Reserve Bank of India today
    announced that ..." — same facts, invented speaker. That label dies; the document's
    other label, its dimensions and its summary all live.
    """
    fabricated = (
        "The MPC noted that system liquidity remained in deficit through the "
        "fortnight, with the weighted average call rate trading above the repo rate."
    )
    genuine = "inflationary pressures from food prices have not abated"
    c, model = client(
        signal_json([label("LIQUIDITY_STRESS", fabricated), label("INFLATION_SURPRISE", genuine)])
    )
    out = c.extract(RBI, document_id="doc-rbi")

    assert model.calls == 1, "a bad span must NOT trigger a retry"
    codes = [r.risk_code.value for r in out.signal.risks]
    assert codes == ["INFLATION_SURPRISE"]
    assert out.signal.summary  # the rest of the reading is intact
    assert out.signal.dimensions.liquidity == pytest.approx(-0.8)


def test_the_verification_rate_reflects_the_drop():
    fabricated = "The MPC noted that system liquidity remained in deficit through the fortnight."
    c, _ = client(
        signal_json(
            [
                label("LIQUIDITY_STRESS", fabricated),
                label("INFLATION_SURPRISE", "inflationary pressures from food prices have not abated"),
            ]
        )
    )
    out = c.extract(RBI)

    assert out.verification.n_total == 2
    assert out.verification_rate == pytest.approx(0.5)
    assert out.verification.drop_rate == pytest.approx(0.5)


def test_a_dropped_label_is_kept_for_audit_with_its_reason():
    """Dropped is not deleted — the hallucination count has to be inspectable."""
    c, _ = client(signal_json([label("RATE_SHOCK", "a sentence that is nowhere in the source")]))
    out = c.extract(RBI)

    assert out.signal.risks == []
    assert len(out.dropped) == 1
    assert out.dropped[0]["risk_code"] == "RATE_SHOCK"
    assert out.dropped[0]["_drop_reason"] == "not_found"


def test_a_too_short_span_is_dropped_not_stretched():
    """Below MIN_EVIDENCE_CHARS the span could match almost anything by accident. The
    client does not extend it to reach the bar; it drops the label."""
    c, model = client(signal_json([label("RATE_SHOCK", "the repo rate")]))
    out = c.extract(RBI)

    assert model.calls == 1
    assert out.signal.risks == []
    assert out.dropped[0]["_drop_reason"] == "too_short"


def test_heavy_fabrication_escalates_via_the_shared_policy():
    """Escalation is `should_escalate`, not a threshold re-typed in the client."""
    c, _ = client(
        signal_json(
            [
                label("RATE_SHOCK", "a sentence that appears nowhere in this source text"),
                label("CONTAGION_RISK", "neither does this one, which is also long enough"),
                label("INFLATION_SURPRISE", "inflationary pressures from food prices have not abated"),
            ]
        )
    )
    out = c.extract(RBI)

    assert out.verification.drop_rate == pytest.approx(2 / 3)
    assert out.escalate


def test_one_bad_span_out_of_three_does_not_escalate():
    c, _ = client(
        signal_json(
            [
                label("RATE_SHOCK", "a sentence that appears nowhere in this source text"),
                label("INFLATION_SURPRISE", "inflationary pressures from food prices have not abated"),
                label("LIQUIDITY_STRESS", "system liquidity remained in deficit through the fortnight"),
            ]
        )
    )
    out = c.extract(RBI)

    assert out.verification.drop_rate == pytest.approx(1 / 3)
    assert not out.escalate


def test_no_response_is_ever_asked_to_fix_a_span():
    """The strongest form of the rule: even when EVERY span fails, the client does not
    go back to the model. Re-asking until a quote passes launders a hallucination."""
    c, model = client(
        signal_json(
            [
                label("RATE_SHOCK", "a sentence that appears nowhere in this source text"),
                label("CONTAGION_RISK", "neither does this one, which is also long enough"),
            ]
        )
    )
    out = c.extract(RBI)

    assert model.calls == 1
    assert out.verification_rate == 0.0
    assert not out.dead_lettered  # a fabrication is not a parse failure


# ---- exactly one repair -------------------------------------------------------------


def test_malformed_json_triggers_exactly_one_repair_and_then_succeeds():
    good = signal_json([label("LIQUIDITY_STRESS", "system liquidity remained in deficit")])
    c, model = client('{"dimensions": {"inflation": 0.1,,}', good)
    out = c.extract(RBI, document_id="doc-2")

    assert model.calls == 2, "one initial call plus exactly one repair"
    assert out.n_attempts == 2
    assert out.attempts[0].reason == "malformed_json"
    assert out.attempts[1].reason == "ok"
    assert out.signal is not None
    assert not out.dead_lettered


def test_a_second_failure_dead_letters_rather_than_retrying_again():
    """Not two repairs. A model that cannot produce the shape twice will not on the third
    attempt, and unbounded retries hide a broken prompt behind a latency graph."""
    c, model = client("not json at all", "still not json")
    out = c.extract(RBI, document_id="doc-3")

    assert MAX_REPAIRS == 1
    assert model.calls == 2, "must not make a third call"
    assert out.dead_lettered
    assert out.signal is None
    assert out.dead_letter.n_attempts == 2


def test_a_schema_violation_also_gets_exactly_one_repair():
    """Repair is for shape failures of every kind, not only unparseable JSON."""
    bad = signal_json([label("A MADE UP RISK", "system liquidity remained in deficit")])
    good = signal_json([label("LIQUIDITY_STRESS", "system liquidity remained in deficit")])
    c, model = client(bad, good)
    out = c.extract(RBI)

    assert model.calls == 2
    assert out.attempts[0].reason == "schema_invalid"
    assert out.signal.risks[0].risk_code.value == "LIQUIDITY_STRESS"


def test_the_repair_prompt_carries_the_errors_and_the_bad_output_back():
    bad = signal_json([label("A MADE UP RISK", "system liquidity remained in deficit")])
    c, model = client(bad, signal_json([]))
    c.extract(RBI)

    repair_prompt = model.prompts[1]
    assert bad in repair_prompt, "the model must see what it actually said"
    assert "risk_code" in repair_prompt, "and why it was rejected"
    assert RBI in repair_prompt, "and the document, so spans can still be copied exactly"


def test_the_repair_prompt_forbids_editing_a_span():
    """A repair may re-ask. It must never nudge the model into adjusting a quote."""
    c, model = client("not json", signal_json([]))
    c.extract(RBI)

    repair_prompt = " ".join(model.prompts[1].lower().split())
    assert "do not rewrite" in repair_prompt
    assert "exact character-for-character substring of the document" in repair_prompt


def test_a_valid_first_answer_is_never_repaired():
    """Zero repairs is the normal case and must stay that way."""
    c, model = client(signal_json([]))
    out = c.extract(RBI)

    assert model.calls == 1
    assert out.n_attempts == 1


def test_a_json_array_of_two_signals_is_repaired_once_then_dead_lettered():
    """One document yields at most one signal, and that survives the repair loop."""
    arr = "[" + signal_json([]) + "," + signal_json([]) + "]"
    c, model = client(arr, arr)
    out = c.extract(RBI)

    assert model.calls == 2
    assert out.dead_lettered
    assert out.dead_letter.reason == "not_a_single_object"


# ---- the dead-letter record ---------------------------------------------------------


def test_the_dead_letter_preserves_enough_to_diagnose(tmp_path):
    q = DeadLetterQueue(tmp_path)
    first, second = '{"dimensions": {,,}', '{"still": "wrong"}'
    c, _ = client(first, second, dlq=q, model="gemma3:4b")
    out = c.extract(RBI, document_id="doc-9")

    letter = out.dead_letter
    assert letter.document_id == "doc-9"
    assert letter.model == "gemma3:4b"
    assert letter.prompt_version == PROMPT_VERSION
    # both raw outputs, byte for byte, un-cleaned
    assert [a.raw_output for a in letter.attempts] == [first, second]
    assert [a.n for a in letter.attempts] == [1, 2]
    assert letter.attempts[0].prompt_version == PROMPT_VERSION
    assert letter.attempts[1].prompt_version == REPAIR_PROMPT_VERSION
    # the errors that caused each rejection
    assert letter.attempts[0].errors and letter.attempts[1].errors
    # enough to identify the document without copying it
    assert letter.document_chars == len(RBI)
    assert len(letter.document_sha256) == 64
    assert letter.document_preview.startswith("The Reserve Bank of India")
    assert letter.created_at


def test_the_dead_letter_is_written_to_disk_and_reads_back(tmp_path):
    q = DeadLetterQueue(tmp_path)
    c, _ = client("nope", "nope again", dlq=q)
    c.extract(RBI, document_id="doc-10")

    rows = q.read_all()
    assert len(rows) == 1
    assert rows[0]["document_id"] == "doc-10"
    assert rows[0]["attempts"][1]["raw_output"] == "nope again"
    assert rows[0]["reason"] == "malformed_json"


def test_a_dead_letter_does_not_move_the_verification_rate():
    """A document that never parsed has no fabrication rate to report. Counting it as
    0% verified would blame the metric for a transport-or-shape problem; counting it as
    100% would hide the failure."""
    c, _ = client("nope", "nope again")
    out = c.extract(RBI)

    assert out.verification.n_total == 0
    assert out.dropped == []
    assert not out.escalate


def test_a_transport_failure_dead_letters_without_a_repair():
    """A 500 is not a shape problem; re-asking the same broken server is not a repair."""

    def dead_server(payload):
        return 500, "upstream is down"

    c = ExtractionClient(transport=dead_server)
    out = c.extract(RBI, document_id="doc-11")

    assert out.dead_lettered
    assert out.dead_letter.reason == "transport_error"
    assert out.dead_letter.n_attempts == 1
    assert "500" in out.dead_letter.attempts[0].errors[0]


# ---- prompt and schema must agree ---------------------------------------------------


def test_the_prompt_lists_exactly_the_schema_codes():
    """Prompt and schema are one decision in two places. If they drift, the model is
    being asked for labels that validation will reject."""
    prompt = load_prompt(PROMPT_VERSION)
    for code in RISK_CODES:
        assert f"`{code}`" in prompt, f"{code} missing from {PROMPT_VERSION}"


def test_the_prompt_carries_the_character_for_character_instruction():
    """ADR-0003's consequence clause. This sentence is the main lever on the headline
    metric, so it is pinned rather than trusted to survive an edit."""
    prompt = load_prompt(PROMPT_VERSION)
    assert "Copy every evidence span CHARACTER FOR CHARACTER from the document." in prompt
    # and the specific failure it exists to prevent
    # The worked example is SYNTHETIC as of v5. A real, plausible sentence here was
    # measurably copied by the model as evidence on unrelated documents — v4 scored
    # 0.7500 and both failures were the prompt's own RBI example. What the prompt must
    # still carry is a worked speaker-substitution failure; what it must NOT carry is a
    # span that would look legitimate if the model quoted it back.
    assert "The Central Bank of Ruritania today announced that" in prompt
    assert "The Ruritanian MPC noted that" in prompt
    assert "Reserve Bank of India" not in prompt, (
        "the worked example must not contain a real, quotable financial sentence — "
        "see the v5 header in prompts/signal_extraction_v5.md"
    )


def test_both_prompts_end_with_the_document_and_nothing_after_it():
    """A measured, non-obvious constraint, pinned so it cannot be undone by a tidy-up.

    `signal_extraction_v1` ended with "Return the JSON object now, and nothing else."
    after the document, and gemma3:4b answered `{}` — two tokens, then stop — on 5 of 5
    documents at temperature 0 under Ollama's JSON grammar. Removing that one line
    produced a full signal on all 5. "JSON:", "Now output the signal object" and "Fill in
    every one of these keys" each brought `{}` back, so this is about the trailing
    imperative, not the wording of it.

    Both prompts therefore end with the document block. Anything the model is told to do
    goes above it.
    """
    rendered = render_extraction_prompt("THE DOCUMENT BODY")
    assert rendered.rstrip().endswith("THE DOCUMENT BODY\n\n---")

    repaired = render_repair_prompt(rendered, "{}", ["summary: Field required"])
    assert repaired.rstrip().endswith("THE DOCUMENT BODY\n\n---")


def test_authoring_comments_never_reach_the_model():
    """The prompt files' `<!-- ... -->` headers are notes to maintainers.

    They also *name* the `{{DOCUMENT}}` placeholder, so leaving them in substitutes a
    second copy of the whole document into the middle of the instructions. This test is
    that bug's headstone.
    """
    rendered = render_extraction_prompt("DOC BODY")
    assert "<!--" not in rendered
    assert "FR-305" not in rendered  # a maintainer's note, not an instruction
    assert rendered.count("DOC BODY") == 1
    assert rendered.startswith("# signal_extraction_v")


def test_the_repair_prompt_puts_the_correction_before_the_original_task():
    repaired = render_repair_prompt(
        render_extraction_prompt("DOC BODY"), "{}", ["summary: Field required"]
    )
    assert repaired.index("Your previous answer") < repaired.index("DOC BODY")


def test_the_prompt_keeps_materiality_and_confidence_apart():
    prompt = load_prompt(PROMPT_VERSION)
    assert "How much the market should care" in prompt
    assert "How sure you are of your own reading" in prompt


def test_the_prompt_says_sentiment_is_a_vector():
    prompt = load_prompt(PROMPT_VERSION)
    assert "vector, never a single number" in prompt


def test_the_document_is_substituted_literally_braces_and_all():
    """`str.format` would raise or silently eat braces, corrupting the one string that
    evidence spans are checked against."""
    doc = 'A notice about {tenant_id} and {"json": true} in filings.'
    assert doc in render_extraction_prompt(doc)


def test_rendering_uses_the_versioned_file_not_an_inline_string():
    template = "TAXONOMY <<{{DOCUMENT}}>>"
    assert render_extraction_prompt("hello", template=template) == "TAXONOMY <<hello>>"
    assert (
        render_repair_prompt("P", "BAD", ["e1"], template="{{ORIGINAL_PROMPT}}|{{BAD_OUTPUT}}|{{ERRORS}}")
        == "P|BAD|- e1"
    )
