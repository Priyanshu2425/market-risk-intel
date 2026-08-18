# repair_v1

<!--
Prompt version: repair_v1 (filename is the version; never edit in place).

Used for the ONE repair attempt allowed by FR-302. It repairs SHAPE only — malformed
JSON, a bad enum, an out-of-range number, a missing field.

It is deliberately NOT used for evidence-span failures. A span that failed verification
is dropped and counted as a hallucination (ADR-0003); re-asking a model to "fix" a span
until it matches is how a hallucination gets laundered into a passing metric. The
verification rule never bends to raise the pass rate.

`{{ORIGINAL_PROMPT}}`, `{{BAD_OUTPUT}}` and `{{ERRORS}}` are substituted by literal
string replacement.

SUPERSEDED BY repair_v2.md. This layout puts the correction *after* the original prompt,
so the prompt ends on a trailing imperative — the shape that makes gemma3:4b answer `{}`
under `format: "json"` at temperature 0. Measured on the first real run: of the four
documents that reached a repair, three came back `{}` a second time and dead-lettered.
repair_v2 moves the correction above the original prompt and changes nothing else.
-->

{{ORIGINAL_PROMPT}}

---

Your previous answer was rejected because it did not match the required shape.

Your previous answer:

{{BAD_OUTPUT}}

What was wrong with it:

{{ERRORS}}

Fix **only** these problems and return the corrected JSON object. One object, no markdown
fence, no commentary.

The SPAN RULE has not changed and is not what failed here. Do not rewrite, extend, trim
or "improve" any `evidence` span while fixing the shape — every span must still be an
exact character-for-character substring of the document. If a fix would require inventing
or altering a quote, drop that risk label instead.
