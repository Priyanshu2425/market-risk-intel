"""Dead-letter queue for extractions that never produced a valid signal.

FR-302: schema failure gets exactly one repair attempt; a second failure goes here "with
the raw output preserved for debugging". That last clause is the whole point — a dead
letter that records only "validation failed" is a log line, not a debugging artefact.

**What a dead letter must be enough for:** reproducing the failure without re-crawling
and without guessing. So it keeps, for every attempt, the model's raw output byte-for-byte
and the exact validation errors, plus the model, the prompt version, and enough of the
document to identify it (sha256 + length + a head preview). The full document is
deliberately *not* copied: FR-106 already stores every document immutably under its id, so
duplicating it here would only make the queue expensive and the two copies divergent.

Model output is never repaired, patched or cleaned on the way in. What the model said is
the evidence.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

__all__ = ["PREVIEW_CHARS", "Attempt", "DeadLetter", "DeadLetterQueue"]

#: How much of the document head to keep for eyeballing. Enough to recognise the document
#: at a glance; not enough to be a second copy of it.
PREVIEW_CHARS = 400


@dataclass(frozen=True)
class Attempt:
    """One call to the model and what came back."""

    #: 1 for the first call, 2 for the repair.
    n: int
    #: Which prompt was sent: `signal_extraction_v1`, then `repair_v1`.
    prompt_version: str
    #: The model's response text, exactly as received. Never cleaned.
    raw_output: str
    #: Short machine reason: malformed_json | schema_invalid | not_a_single_object |
    #: transport_error.
    reason: str
    #: Human-readable validation errors, as fed back into the repair prompt.
    errors: list[str]
    latency_ms: int = 0


@dataclass(frozen=True)
class DeadLetter:
    """One document that could not be turned into a signal.

    Note what is *not* here: nothing about evidence verification. A span that fails
    verification is dropped and counted as a hallucination — that is a successful
    extraction with a low verification rate, not a dead letter. Mixing the two would let
    a fabrication rate hide inside an error queue.
    """

    document_id: str
    model: str
    #: The extraction prompt version in force, e.g. `signal_extraction_v1`.
    prompt_version: str
    #: Why it ended up here — the reason of the final attempt.
    reason: str
    attempts: list[Attempt]
    document_sha256: str
    document_chars: int
    document_preview: str
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    @property
    def n_attempts(self) -> int:
        return len(self.attempts)

    @classmethod
    def build(
        cls,
        *,
        document_id: str,
        document: str,
        model: str,
        prompt_version: str,
        attempts: list[Attempt],
    ) -> DeadLetter:
        return cls(
            document_id=document_id,
            model=model,
            prompt_version=prompt_version,
            reason=attempts[-1].reason if attempts else "unknown",
            attempts=list(attempts),
            document_sha256=hashlib.sha256(document.encode("utf-8")).hexdigest(),
            document_chars=len(document),
            document_preview=document[:PREVIEW_CHARS],
        )

    def to_dict(self) -> dict:
        return asdict(self)


class DeadLetterQueue:
    """Append-only JSONL sink, one file per day.

    A file per day rather than per document: the queue is read by grepping it, and 3,000
    tiny files are worse for that than one. `path_for` is exposed so callers can point a
    reader at the right file.
    """

    def __init__(self, directory: str | Path):
        self.directory = Path(directory)

    def path_for(self, when: datetime | None = None) -> Path:
        day = (when or datetime.now(UTC)).strftime("%Y-%m-%d")
        return self.directory / f"dead-letters-{day}.jsonl"

    def write(self, letter: DeadLetter) -> Path:
        path = self.path_for()
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(letter.to_dict(), ensure_ascii=False) + "\n")
        return path

    def read_all(self) -> list[dict]:
        """Every dead letter on disk, oldest file first. For tests and for triage."""
        out: list[dict] = []
        for path in sorted(self.directory.glob("dead-letters-*.jsonl")):
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    out.append(json.loads(line))
        return out
