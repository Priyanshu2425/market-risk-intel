# repair_v2

<!--
Prompt version: repair_v2 (filename is the version; never edit in place).

Used for the ONE repair attempt allowed by FR-302. It repairs SHAPE only — malformed
JSON, a bad enum, an out-of-range number, a missing field.

It is deliberately NOT used for evidence-span failures. A span that failed verification is
dropped and counted as a hallucination (ADR-0003); re-asking a model to "fix" a span until
it matches is how a hallucination gets laundered into a passing metric. The verification
rule never bends to raise the pass rate.

WHY THE CORRECTION COMES FIRST AND THE ORIGINAL PROMPT LAST. `repair_v1` appended the
correction after `{{ORIGINAL_PROMPT}}`, which put a trailing imperative at the end of the
prompt — the exact shape that makes gemma3:4b answer `{}` under `format: "json"` at
temperature 0 (measured; see the header of `signal_extraction_v2.md`). So the whole
correction block sits above, and the prompt still ends with the document and its `---`
rule. Keep it that way.

`{{ORIGINAL_PROMPT}}`, `{{BAD_OUTPUT}}` and `{{ERRORS}}` are substituted by literal string
replacement.
-->

Your previous answer to the task below was rejected because it did not match the required
shape.

Your previous answer:

{{BAD_OUTPUT}}

What was wrong with it:

{{ERRORS}}

Fix **only** these problems. Return one corrected JSON object with every required key
filled in — never an empty object, never a markdown fence, never any commentary.

The SPAN RULE has not changed and is not what failed here. Do not rewrite, extend, trim or
"improve" any `evidence` span while fixing the shape — every span must still be an exact
character-for-character substring of the document. If a fix would require inventing or
altering a quote, drop that risk label instead.

The original task follows, unchanged.

===============================================================================

{{ORIGINAL_PROMPT}}
