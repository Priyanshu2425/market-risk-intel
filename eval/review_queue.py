"""Rank the golden set by how much a human's attention is worth on each document.

Correcting 52 documents in file order wastes the scarce resource. Most labels are
uncontroversial; a handful decide whether the F1 computed from this set means anything.
So the queue is ordered by doubt, and every entry says what specifically to rule on.

The ordering signals, highest first:

  FLAGGED    the labeller wrote a doubt into `notes` — always read these
  LOW-CONF   a label carries confidence <= 0.6, i.e. the labeller half-believed it
  BOUNDARY   a document with exactly one label, where dropping it flips the document
             to a negative — the single highest-leverage correction available
  THIN       the extraction is short enough that it may be boilerplate, not content
"""

from __future__ import annotations

import json
import pathlib
import textwrap

GOLDEN = pathlib.Path("eval/golden/golden_set.json")
OUT = pathlib.Path("eval/golden/REVIEW.md")
LOW_CONFIDENCE = 0.6
THIN_WORDS = 200


#: Words a labeller uses when they are genuinely unsure, as opposed to when they are
#: merely explaining themselves. Every labeller wrote notes on every document, so the
#: presence of notes discriminates nothing — the LANGUAGE in them does.
DOUBT = (
    "uncertain", "unsure", "borderline", "defensible", "closest call", "weakest",
    "could defensibly", "a corrector", "arguably", "disagree", "not defend",
    "most likely to be overturned", "droppable", "would not be wrong", "hardest",
)


def score(row: dict) -> tuple[int, list[str]]:
    reasons, points = [], 0
    notes = (row.get("notes") or "").lower()
    hits = [w for w in DOUBT if w in notes]
    if hits:
        points += 4
        reasons.append(f"FLAGGED — labeller wrote {hits[0]!r}")
    weak = [r for r in row["risks"] if r.get("confidence", 1.0) <= LOW_CONFIDENCE]
    if weak:
        points += 3 * len(weak)
        reasons.append(f"LOW-CONF ({', '.join(r['risk_code'] for r in weak)})")
    if len(row["risks"]) == 1:
        points += 2
        reasons.append("BOUNDARY — dropping this one label makes the document a negative")
    words = len((pathlib.Path(row["path"]) / "extracted.md").read_text().split())
    if words < THIN_WORDS:
        points += 2
        reasons.append(f"THIN — {words} words, check it is content and not boilerplate")
    return points, reasons


def main() -> None:
    rows = json.loads(GOLDEN.read_text())
    ranked = sorted(rows, key=lambda r: -score(r)[0])
    needs = [r for r in ranked if score(r)[0] > 0]

    out = [
        "# Correction queue",
        "",
        f"{len(rows)} documents, **{len(needs)} want a human ruling**. They are ordered by",
        "how much your attention buys — the top of this list decides whether the F1",
        "computed from this set means anything; the bottom is housekeeping.",
        "",
        "Every label already verifies: each evidence span is a character-for-character",
        "substring of its document. **What cannot be checked automatically is judgement** —",
        "whether the right code was chosen, and whether a document is really a negative.",
        "That is the whole of what is being asked of you.",
        "",
        "Edit `eval/golden/labels/batch*.json`, then re-run:",
        "",
        "```bash",
        ".venv/bin/python -m eval.build_golden   # refuses to build if anything breaks",
        "```",
        "",
        "---",
        "",
    ]

    for i, row in enumerate(needs, 1):
        _, reasons = score(row)
        title = (row.get("title") or row["doc_id"])[:96]
        out += [
            f"## {i}. {title}",
            "",
            (
                f"`{row['doc_id']}` · {row.get('source_id')} · "
                f"{'NEGATIVE' if row['is_negative'] else str(len(row['risks'])) + ' label(s)'}"
                f" · materiality {row['materiality']}"
            ),
            "",
            "**Why it is here:** " + "; ".join(reasons),
            "",
        ]
        for r in row["risks"]:
            out += [
                (
                    f"- `{r['risk_code']}` {r['severity']}/{r['horizon']} "
                    f"conf {r.get('confidence')}"
                ),
                f"  > {textwrap.shorten(r['evidence'], 220, placeholder=' …')}",
            ]
        if row.get("notes"):
            out += ["", "**The labeller's own doubt:**", "",
                    "> " + row["notes"].replace("\n", "\n> ")]
        out += ["", f"Read it: `{row['path']}/extracted.md`", "", "---", ""]

    OUT.write_text("\n".join(out))
    print(f"{len(needs)} of {len(rows)} documents need a ruling -> {OUT}")
    for i, row in enumerate(needs[:8], 1):
        print(f"  {i}. {(row.get('title') or row['doc_id'])[:66]}")


if __name__ == "__main__":
    main()
