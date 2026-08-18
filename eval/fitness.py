"""Decide whether a document is fit to be in the golden set at all.

THE DISTINCTION THIS FILE EXISTS TO HOLD
----------------------------------------
There are two very different reasons a document might be awkward, and only one of them
is grounds for removal:

  UNFIT       the extraction failed. What is on disk is site chrome — a cookie banner, a
              PDF-reader prompt, an about-us paragraph — and not the document. Scoring a
              model on this measures the crawler, not the extractor. REMOVE.

  AMBIGUOUS   the extraction is fine and the document itself is genuinely hard to read.
              A speech that says both "cooperation is fraying" and "we are open for
              business" is ambiguous IN THE WORLD. KEEP.

Removing ambiguous documents is selection bias: they are the documents the model will
also find hard, so a set with them stripped out reports a number that cannot be
reproduced against a real corpus. It is the same defect as leakage — flattering offline,
worthless live — and it is the reason this module refuses to look at labeller confidence
at all. Fitness is a property of the TEXT. Difficulty is a property of the SUBJECT. Only
the first is checked here.
"""

from __future__ import annotations

import pathlib
import re

#: Boilerplate that appears on a page because of the site, not the document. Matched
#: against whole PARAGRAPHS, not the raw text — see `_chrome_share`.
CHROME = (
    "an official website of the united states government",
    "here's how you know",
    "adobe acrobat reader",
    "you will need adobe",
    "javascript is disabled",
    "enable javascript",
    "cookies on this site",
    "we use cookies",
    "skip to main content",
    "browser is out of date",
    "subscribe to our newsletter",
    # .gov and regulator furniture, learned from a real failure: an FDIC closed-meeting
    # notice whose only document-specific line was a contact address, with every other
    # paragraph being the government banner, PDF help, a subscribe prompt and an
    # about-us blurb. Measuring the matched PHRASE let it through at 5% "chrome";
    # measuring the PARAGRAPH puts it at 89%, which is what a reader would say.
    "the .gov means",
    "the site is secure",
    "pdf help",
    "information on downloading",
    "subscribe to fdic",
    "about the fdic",
    "is an independent agency created by the congress",
)

#: Site furniture is terse. A content paragraph that happens to contain "subscribe to" is
#: still content, so a chrome phrase only counts inside a SHORT paragraph.
#:
#: This bound exists because the version without it read a single-paragraph RBI
#: post-policy press-conference transcript — one of the most material documents in the
#: corpus — as "100% boilerplate", on the strength of one generic phrase. Twice now a
#: heuristic here has condemned a material document; both times the fix was to make the
#: rule narrower rather than to accept the result.
CHROME_PARA_MAX_WORDS = 60

#: FIRST VERSION OF THIS FILE WAS WRONG, AND THE MISTAKE IS INSTRUCTIVE.
#: It disqualified anything under 200 words, which condemned "Federal Reserve issues FOMC
#: statement" at 156 words — one of the most material documents in finance, and terse by
#: design. Central banks and regulators write short on purpose; brevity is a house style,
#: not a failed extraction. Length alone now disqualifies NOTHING.
#:
#: What actually distinguishes site chrome from a short document is STRUCTURE: chrome is
#: boilerplate and links with no prose around it. So a document fails only when it is
#: short AND has no real sentences, or when boilerplate dominates what little text exists.
MIN_WORDS = 120                 # the extractor's own floor; below it nothing was extracted
SHORT = 250                     # short enough that structure has to justify it
MAX_CHROME_SHARE = 0.20
MIN_SENTENCES = 3


def assess(text: str) -> tuple[bool, list[str]]:
    """Return (fit, reasons_it_is_not). Judges the text, never the subject."""
    reasons = []
    words = text.split()

    sentences = [s for s in re.split(r"[.!?]\s", text) if len(s.split()) >= 5]
    links = len(re.findall(r"\[[^\]]+\]\([^)]+\)", text))

    if len(words) < MIN_WORDS:
        reasons.append(f"{len(words)} words — below the extractor's own floor")

    # Short is fine. Short WITH no prose is a stub. A 156-word FOMC statement has
    # sentences; a 151-word meeting notice is a banner, an address and a vote table.
    if len(words) < SHORT and len(sentences) < MIN_SENTENCES:
        reasons.append(
            f"{len(words)} words and only {len(sentences)} real sentences — "
            f"a stub or a table, not prose"
        )

    share, chrome_paras, total_paras = _chrome_share(text)
    if total_paras and share > MAX_CHROME_SHARE:
        reasons.append(
            f"{chrome_paras} of {total_paras} paragraphs are site boilerplate "
            f"({share:.0%}) — chrome, not a document"
        )

    # A page that is mostly a link list is navigation, not a document.
    if links > max(len(sentences), 3) * 2:
        reasons.append(f"{links} links against {len(sentences)} sentences — a nav page")

    return (not reasons), reasons


def _chrome_share(text: str) -> tuple[float, int, int]:
    """What share of the document's PARAGRAPHS are site furniture rather than content.

    Paragraph-level on purpose. A real document on a .gov site carries the government
    banner too; what separates it from a stub is that the banner is one paragraph among
    many rather than eight paragraphs out of nine.
    """
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if len(p.split()) >= 3]
    if not paras:
        return 0.0, 0, 0
    chrome = sum(
        1
        for p in paras
        if len(p.split()) <= CHROME_PARA_MAX_WORDS
        and any(c in p.lower() for c in CHROME)
    )
    return chrome / len(paras), chrome, len(paras)


def assess_path(path: str | pathlib.Path) -> tuple[bool, list[str]]:
    md = pathlib.Path(path) / "extracted.md"
    if not md.exists():
        return False, ["no extracted.md"]
    return assess(md.read_text())
