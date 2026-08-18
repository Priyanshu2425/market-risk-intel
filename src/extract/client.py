"""The extraction client — document in, verified signal out.

One call per document to Ollama (`POST /api/generate`, `format: "json"`, temperature 0),
then four steps that must happen in this order and no other:

    1. parse + validate       -> src/extract/schema.py
    2. ONE repair retry       -> prompts/repair_v*.md, on schema failure only
    3. verify evidence spans  -> src/verify/evidence.py   (never citation_firewall directly)
    4. consult escalation     -> src/extract/escalation.py

WHY THE ORDER MATTERS
---------------------
Repair (2) comes before verification (3), and never after. A schema failure means the
model did not answer the question asked, so asking again is reasonable. A span failure
means the model *fabricated a quote* — and re-asking until the quote passes is how a
hallucination gets laundered into a passing headline metric. So:

    A label whose evidence span fails verification is DROPPED and counted as a
    hallucination. It is never repaired, never re-asked, never "fixed" by trimming the
    model's span until it matches, and never kept at a lower confidence.

If the verification rate is bad, the lever is `prompts/` and a new prompt version. It is
never the verification rule (ADR-0003). Nothing in this module can weaken that rule: the
client does not own it, it calls it.

The dropped labels are not deleted from the record — they come back in
`ExtractionOutcome.dropped` carrying a `_drop_reason`, so the hallucination count stays
auditable, and the verification rate on the outcome is the project's headline metric for
that document.

TRANSPORT IS INJECTED
---------------------
`transport` is a callable, following the same pattern as `src/ingest/discover.py`'s
`fetch`. Tests substitute a function and exercise the real policy logic; nothing under
`tests/` needs Ollama running. `HttpTransport` is the default and the only place httpx
appears.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from src.extract.dlq import Attempt, DeadLetter, DeadLetterQueue
from src.extract.escalation import should_escalate
from src.extract.schema import RiskLabel, SchemaError, SignalExtraction, parse_signal
from src.verify.evidence import VerificationResult, verify_labels

__all__ = [
    "DEFAULT_MODEL",
    "OLLAMA_GENERATE_URL",
    "PROMPTS_DIR",
    "PROMPT_VERSION",
    "REPAIR_PROMPT_VERSION",
    "ExtractionClient",
    "ExtractionOutcome",
    "HttpTransport",
    "Transport",
    "TransportError",
    "load_prompt",
    "render_extraction_prompt",
    "render_repair_prompt",
]

OLLAMA_GENERATE_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "gemma3:4b"

#: FR-305: `prompt_version` is a git-tracked constant recorded on every row. The filename
#: IS the version — `prompts/signal_extraction_v1.md` is never edited in place, it is
#: superseded by a `_v2`. Prompt wording is the main lever on the headline metric, so a
#: measured verification rate is only meaningful next to the version that produced it.
#:
#: v1 and v2 are superseded and kept in `prompts/` rather than deleted, each with the
#: measurement that retired it in its header: v1 produced `{}` from gemma3:4b on 5 of 5
#: documents (trailing imperative after the document); v2 scored 5/6 spans verified and
#: lost its one span to the prompt's own worked example being quoted as evidence. That is
#: the versioning doing its job — a measured rate means nothing without the prompt that
#: measured it.
PROMPT_VERSION = "signal_extraction_v5"
REPAIR_PROMPT_VERSION = "repair_v2"

PROMPTS_DIR = Path(__file__).resolve().parents[2] / "prompts"

#: The one repair allowed by FR-302. Named rather than inlined so the test that asserts
#: "exactly one, not zero and not two" has something to point at.
MAX_REPAIRS = 1

#: `(payload) -> (status_code, body_text)`.
Transport = Callable[[dict], tuple[int, str]]


class TransportError(RuntimeError):
    """The model could not be reached, or answered with a non-200."""


#: `<!-- ... -->` blocks in a prompt file are authoring notes for whoever maintains it —
#: why the file is shaped the way it is, what broke last time. They are stripped before
#: the prompt is sent.
_COMMENT = re.compile(r"<!--.*?-->\s*", re.DOTALL)


def load_prompt(version: str, *, directory: Path | None = None) -> str:
    """Read a versioned prompt file, minus its authoring comments.

    `version` is the filename stem, and the stem is the version — there is no version
    constant inside the file to drift away from its name.

    Comments are stripped for two reasons, and the second one is not cosmetic. They are
    notes to maintainers, so the model should not be spending attention on them; and they
    discuss the `{{DOCUMENT}}` placeholder by name, so leaving them in would substitute a
    second copy of the whole document into the middle of the instructions. That was a real
    bug, caught by a test that expected the correction to precede the document and found
    the document above it.
    """
    text = (directory or PROMPTS_DIR).joinpath(f"{version}.md").read_text(encoding="utf-8")
    return _COMMENT.sub("", text)


def render_extraction_prompt(document: str, *, template: str | None = None) -> str:
    """Substitute the document into the extraction prompt.

    Literal replacement, not `str.format` — financial documents contain braces (JSON
    samples, LaTeX-ish notation, `{tenant_id}` in a technical notice) and `.format` would
    either raise or silently eat them. Eating a brace would corrupt the document the
    evidence span is checked against, which is the one string in this system that must
    survive untouched.
    """
    return (template if template is not None else load_prompt(PROMPT_VERSION)).replace(
        "{{DOCUMENT}}", document
    )


def render_repair_prompt(
    original_prompt: str, bad_output: str, errors: list[str], *, template: str | None = None
) -> str:
    """Build the single repair prompt: the original ask, the bad answer, the errors.

    It re-asks. It does not tell the model what to write, and it does not touch any
    evidence span.
    """
    tpl = template if template is not None else load_prompt(REPAIR_PROMPT_VERSION)
    return (
        tpl.replace("{{ORIGINAL_PROMPT}}", original_prompt)
        .replace("{{BAD_OUTPUT}}", bad_output)
        .replace("{{ERRORS}}", "\n".join(f"- {e}" for e in errors))
    )


@dataclass
class ExtractionOutcome:
    """Everything one document produced, including its failures.

    `signal` is None exactly when `dead_letter` is set — the two are the success and
    failure branches of the same call.
    """

    document_id: str
    model: str
    prompt_version: str
    #: The signal, with fabricated labels already removed. None if the document dead-lettered.
    signal: SignalExtraction | None
    #: Verification of the model's evidence spans. Its `verification_rate` is the headline
    #: metric for this document.
    verification: VerificationResult
    #: Labels removed because their span was not in the document, each with `_drop_reason`.
    #: Kept, not deleted, so the hallucination count is auditable.
    dropped: list[dict]
    #: True when FR-304's evidence-drop trigger fired. From `should_escalate`, not
    #: reimplemented here.
    escalate: bool
    #: Model calls made: 1 normally, 2 when a repair was needed. Never more.
    attempts: list[Attempt] = field(default_factory=list)
    dead_letter: DeadLetter | None = None
    latency_ms: int = 0

    @property
    def n_attempts(self) -> int:
        return len(self.attempts)

    @property
    def verification_rate(self) -> float:
        """Share of this document's emitted labels whose evidence span checked out."""
        return self.verification.verification_rate

    @property
    def dead_lettered(self) -> bool:
        return self.dead_letter is not None


class HttpTransport:
    """The real transport: `POST /api/generate` with `format: json`. Only httpx user here."""

    def __init__(self, url: str = OLLAMA_GENERATE_URL, timeout: float = 180.0):
        self.url = url
        self.timeout = timeout

    def __call__(self, payload: dict) -> tuple[int, str]:
        import httpx  # local import so importing this module never requires the network stack

        r = httpx.post(self.url, json=payload, timeout=self.timeout)
        return r.status_code, r.text


class ExtractionClient:
    """Runs one document through extraction, validation, verification and escalation."""

    def __init__(
        self,
        *,
        transport: Transport | None = None,
        model: str = DEFAULT_MODEL,
        dlq: DeadLetterQueue | None = None,
        prompt_version: str = PROMPT_VERSION,
        repair_prompt_version: str = REPAIR_PROMPT_VERSION,
        prompts_dir: Path | None = None,
        options: dict | None = None,
    ):
        self.transport: Transport = transport or HttpTransport()
        self.model = model
        self.dlq = dlq
        self.prompt_version = prompt_version
        self.repair_prompt_version = repair_prompt_version
        self._prompts_dir = prompts_dir
        # FR-305: temperature 0 and a fixed seed. Reproducibility is not optional when the
        # output is a financial claim someone has to stand behind.
        self.options = options if options is not None else {"temperature": 0, "seed": 0}

    # ---- model call -----------------------------------------------------------------

    def _generate(self, prompt: str) -> tuple[str, int]:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "format": "json",  # Ollama's constrained JSON decoding
            "stream": False,
            "options": self.options,
        }
        started = time.perf_counter()
        status, body = self.transport(payload)
        elapsed = int((time.perf_counter() - started) * 1000)
        if status != 200:
            raise TransportError(f"ollama returned HTTP {status}: {body[:200]}")
        try:
            envelope = json.loads(body)
        except json.JSONDecodeError as exc:
            raise TransportError(f"ollama envelope is not JSON: {exc.msg}") from exc
        if "response" not in envelope:
            raise TransportError(f"ollama envelope has no 'response' key: {sorted(envelope)[:8]}")
        return envelope["response"], elapsed

    # ---- the pipeline ---------------------------------------------------------------

    def extract(self, document: str, *, document_id: str = "unknown") -> ExtractionOutcome:
        """Extract one signal from one document.

        On schema failure: exactly one repair attempt, then dead-letter. On span failure:
        drop the label. Those are different failures and are never treated alike.
        """
        base_prompt = render_extraction_prompt(
            document, template=self._template(self.prompt_version)
        )
        attempts: list[Attempt] = []
        prompt = base_prompt
        prompt_version = self.prompt_version
        signal: SignalExtraction | None = None

        for n in range(1, MAX_REPAIRS + 2):  # 1 initial call + MAX_REPAIRS repairs
            try:
                raw, latency = self._generate(prompt)
            except TransportError as exc:
                attempts.append(
                    Attempt(
                        n=n,
                        prompt_version=prompt_version,
                        raw_output="",
                        reason="transport_error",
                        errors=[str(exc)],
                    )
                )
                break

            try:
                signal = parse_signal(raw)
            except SchemaError as exc:
                attempts.append(
                    Attempt(
                        n=n,
                        prompt_version=prompt_version,
                        raw_output=raw,
                        reason=exc.reason,
                        errors=exc.errors,
                        latency_ms=latency,
                    )
                )
                if n > MAX_REPAIRS:  # the repair was already used; no third chance
                    break
                prompt = render_repair_prompt(
                    base_prompt,
                    raw,
                    exc.errors,
                    template=self._template(self.repair_prompt_version),
                )
                prompt_version = self.repair_prompt_version
                continue

            attempts.append(
                Attempt(
                    n=n,
                    prompt_version=prompt_version,
                    raw_output=raw,
                    reason="ok",
                    errors=[],
                    latency_ms=latency,
                )
            )
            break

        total_ms = sum(a.latency_ms for a in attempts)

        if signal is None:
            return self._dead_letter(document, document_id, attempts, total_ms)

        return self._verify(signal, document, document_id, attempts, total_ms)

    # ---- steps 3 and 4 --------------------------------------------------------------

    def _verify(
        self,
        signal: SignalExtraction,
        document: str,
        document_id: str,
        attempts: list[Attempt],
        total_ms: int,
    ) -> ExtractionOutcome:
        """Drop every label whose evidence span is not genuinely in the document.

        Verification runs through `src/verify/evidence.py` — the adapter — and never
        `citation_firewall`, so the library's "claim/span" vocabulary stops at that
        boundary and everything here stays in risk labels and evidence spans.

        The model's span is passed through untouched. Nothing in this method may edit a
        span to make it match; that would be forging the evidence rather than checking it.
        """
        emitted = [r.model_dump(mode="json") for r in signal.risks]
        result = verify_labels(emitted, document, span_key="evidence")

        kept = [RiskLabel.model_validate(label) for label in result.kept]
        verified_signal = signal.with_risks(kept)

        return ExtractionOutcome(
            document_id=document_id,
            model=self.model,
            prompt_version=self.prompt_version,
            signal=verified_signal,
            verification=result,
            dropped=result.dropped,
            escalate=should_escalate(result),
            attempts=attempts,
            latency_ms=total_ms,
        )

    def _dead_letter(
        self, document: str, document_id: str, attempts: list[Attempt], total_ms: int
    ) -> ExtractionOutcome:
        letter = DeadLetter.build(
            document_id=document_id,
            document=document,
            model=self.model,
            prompt_version=self.prompt_version,
            attempts=attempts,
        )
        if self.dlq is not None:
            self.dlq.write(letter)
        return ExtractionOutcome(
            document_id=document_id,
            model=self.model,
            prompt_version=self.prompt_version,
            signal=None,
            # No labels were emitted, so there is no fabrication rate to read. n_total=0
            # makes the rate 1.0 and `should_escalate` False by design: a document that
            # failed to parse is a dead letter, not a hallucination, and must not quietly
            # inflate or deflate the headline metric.
            verification=VerificationResult(kept=[], dropped=[], n_total=0),
            dropped=[],
            escalate=False,
            attempts=attempts,
            dead_letter=letter,
            latency_ms=total_ms,
        )

    def _template(self, version: str) -> str:
        return load_prompt(version, directory=self._prompts_dir)
