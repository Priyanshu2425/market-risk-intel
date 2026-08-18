# Evidence verification is exact-substring, not fuzzy matching

PRD-001 FR-303 specified verifying evidence spans with "normalized fuzzy matching
(>= 0.92 token-set ratio)". The first real extraction run showed that threshold is too
lenient, so verification is now **exact substring containment after aggressive
normalisation**. Fuzzy matching is dropped entirely.

## What happened

Gemma 3 was asked to extract risk labels from an RBI liquidity statement. It returned
this evidence span:

> "**The MPC noted that** system liquidity remained in deficit through the fortnight,
> with the weighted average call rate trading above the repo rate."

The document actually says:

> "**The Reserve Bank of India today announced that** system liquidity remained in
> deficit through the fortnight, with the weighted average call rate trading above the
> repo rate."

The model **fabricated the attribution**. Because the remaining ~85% of the sentence
matched, fuzzy similarity scored **0.944** and the 0.92 threshold passed it.

In a financial-risk product this is not a cosmetic error. Whether a statement came from
an RBI announcement or from the Monetary Policy Committee changes what the signal
means and who is accountable for it. A pipeline whose entire credibility claim rests on
traceability cannot let a re-attributed quote through.

## The rule

Normalise both document and span — Unicode NFKC, smart quotes to ASCII, en/em dashes to
hyphen, non-breaking spaces to space, whitespace collapsed, lowercased, trailing
punctuation stripped — then require the span to be an **exact substring** of the
document. Anything else is dropped and counted as a hallucination.

Normalisation exists to absorb encoding and whitespace noise from HTML extraction. It
does not exist to absorb paraphrase. "Verbatim" means verbatim.

## Considered options

Raising the fuzzy threshold to 0.98 was considered and rejected: it still admits short
paraphrases in long spans, and the threshold would be a tuned magic number rather than
a principle. Requiring a long common substring has the same problem in a different
shape.

Exact matching risks false negatives when an extractor mangles characters mid-span. That
is the correct direction to fail — a dropped true label costs recall, an admitted
fabricated one costs the product's credibility.

## Consequences

- The measured verification rate will be **lower** than fuzzy matching would report, and
  is the honest number. Comparisons against systems using fuzzy thresholds are not
  like-for-like.
- Extraction quality now depends on normalisation quality; the normaliser is unit-tested
  against real HTML-derived text, not synthetic strings.
- Prompts must instruct the model to copy spans character-for-character, and the
  hallucination rate becomes a prompt-engineering feedback signal rather than a
  threshold to tune.
- FR-303 in PRD-001 is superseded by this ADR.
