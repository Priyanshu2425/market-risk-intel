# How to label a golden-set document

You are producing the **reference answer** a machine's output will be scored against.
Everything here follows from that: if you guess, the metric measures your guess.

## The rule that outranks the others

**The pre-labeller must not be the model under evaluation.** The model being measured is
`gemma3:4b` running locally. Nothing in this process may consult it, and no label may be
copied from its output. A golden set graded by the thing it grades measures agreement,
not accuracy.

## What you produce per document

```json
{
  "doc_id": "…",
  "dimensions": {"inflation": 0.0, "growth": 0.0, "liquidity": 0.0,
                 "credit": 0.0, "policy": 0.0, "geopolitical": 0.0},
  "risks": [
    {"risk_code": "LIQUIDITY_STRESS", "severity": "high", "horizon": "immediate",
     "confidence": 0.9, "evidence": "…verbatim from the document…"}
  ],
  "materiality": 0.0,
  "confidence": 0.9,
  "summary": "…",
  "is_negative": false,
  "notes": "anything a human corrector needs to know about a close call"
}
```

## Evidence spans

**Copy character for character from `extracted.md`.** Same words, same numbers, same
punctuation, and above all **the same speaker**. Do not paraphrase, shorten, tidy, or
merge two sentences.

The failure this exists to stop, from this project's own first run: a model rewrote
*"The Reserve Bank of India today announced that…"* as *"The MPC noted that…"*. Every
fact survived; the speaker was invented. In finance that changes what the claim means and
who is accountable for it.

A span you cannot copy exactly is a label you do not write. **An omitted label costs
nothing here. A wrong reference label corrupts every score computed from it forever.**

Verify each span yourself before moving on:

```bash
.venv/bin/python -c "
from src.verify.evidence import verify_span
doc = open('data/documents/…/extracted.md').read()
print(verify_span('YOUR SPAN', doc))"
```

## The taxonomy is closed

Exactly the 18 codes in `src/extract/schema.py`. A risk that does not fit one of them is
not labelled — inventing a nineteenth is the error the closed set exists to prevent.

## The distinctions people get wrong

- **materiality vs confidence.** Materiality is about the world: would a market
  participant care? Confidence is about you: how sure are you of your own reading? A
  clearly written trivial press release is *high confidence, low materiality*.
- **severity vs confidence.** Severity is how bad the risk is; confidence is how sure you
  are that it is there.
- **dimensions are a vector, never a scalar.** All six are required. An axis the document
  is silent on is `0.0` — that is a statement ("this document says nothing about
  credit"), not a missing value. Negative is the risk-adverse direction on every axis.

## Negatives

A document with no material risk gets `"risks": []`, low materiality, and
`"is_negative": true`. **This is a correct and common answer.** Central banks and
regulators publish a great deal of administrative prose. Do not manufacture a risk label
to make a document feel worth labelling — a false positive in the reference is worse than
an empty one, because it teaches the metric that invention is correct.

Two documents were nominated as negatives by title. Treat that as a hint, not a verdict:
read them and decide. If a nominated document turns out to be material, label it properly
and say so in `notes`.

## When you are unsure

Write the label you believe is right, then say plainly in `notes` what the doubt is. A
flagged uncertainty is cheap for the human corrector to resolve. A silent guess is not.

## Ruling: the sign of the `policy` axis

Added after a labeller hit a genuine ambiguity, and now recorded in `CONTEXT.md`.

**Negative is the risk-adverse direction on every axis**, and `0.0` is a positive
statement ("this document says nothing about credit"), never a missing value.

**The `policy` axis tracks the macro policy *stance* — monetary and fiscal — where
accommodation is positive and its withdrawal is negative.** A change in *prudential
rules* is carried by the risk codes `REGULATORY_TIGHTENING` and `REGULATORY_EASING`, and
must not also be used to push this axis around. Scoring a relaxed capital requirement as
policy `+0.2` *and* labelling it `REGULATORY_EASING` counts one fact twice and makes the
axis untrendable.

Before this ruling, a relaxed capital requirement read as *supportive* to a macro analyst
and *risk-increasing* to a financial-stability analyst — so the axis was measuring two
different things depending on who held the pen.

## A negative is not the same as an unimportant document

`is_negative: true` means **this document asserts no risk**. It does not mean the
document does not matter, and the two really do come apart:

> The Fed's annual stress-test results quote $708bn of losses and a 39% commercial
> real-estate decline. Every one of those numbers belongs to a *hypothetical* scenario,
> so the document asserts no risk — labelling `CREDIT_DETERIORATION` off them would read
> a stress scenario as a forecast. Yet the release moves bank valuations.
>
> Correct labelling: `risks: []`, `is_negative: true`, **materiality 0.40**.

So do not reach for a low materiality just because the risk list came out empty. Score
materiality on whether a market participant would care, and leave the risk list to say
what the document actually claims.
