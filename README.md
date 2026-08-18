# Market Risk Intelligence

Turns unstructured financial web content into structured risk signals where **every
claim is traceable to the exact sentence that produced it**.

> **Status: incomplete.** The evidence-verification core and the source registry are
> built and tested. The fetcher, taxonomy prompt, and golden set are not. See
> [`../STATUS.md`](../STATUS.md) for what remains and in what order.

## The headline metric

Not F1. **Evidence-verification rate** — the share of model-emitted claims whose quoted
span genuinely exists in the source document.

It is automatic, objective, needs no hand-labelling, and measures hallucination
directly. A 60-document golden set gives risk-label F1 alongside it, with honestly wide
confidence intervals at that sample size
([ADR-0001](docs/adr/0001-evidence-verification-is-the-headline-metric.md)).

## Why this exists — a real failure, on the first run

Gemma 3 was asked to extract risk labels from an RBI liquidity statement. It returned
this as its supporting quote:

> "**The MPC noted that** system liquidity remained in deficit through the fortnight,
> with the weighted average call rate trading above the repo rate."

The document says:

> "**The Reserve Bank of India today announced that** system liquidity remained in
> deficit through the fortnight, with the weighted average call rate trading above the
> repo rate."

The model **invented the attribution**. Roughly 85% of the sentence matched, so fuzzy
similarity scored **0.944** — past the **0.92 threshold this project's own PRD
specified**.

That is not a cosmetic error. Whether a statement came from an RBI announcement or from
the Monetary Policy Committee changes what the signal means and who is accountable for
it. A product whose entire credibility rests on traceability cannot pass a re-attributed
quote.

**So fuzzy matching was removed entirely.** Verification is exact substring containment
after aggressive normalisation — Unicode NFKC, smart quotes, dashes, non-breaking
spaces, collapsed whitespace. Normalisation absorbs *encoding* noise from HTML
extraction; it does not absorb paraphrase. Verbatim means verbatim
([ADR-0003](docs/adr/0003-verbatim-means-exact-substring.md), superseding PRD-001 FR-303).

```
tests/  ->  54 passed
```

The one that matters is `test_reattributed_quote_is_rejected`, which pins that exact
failure so it cannot return.

That rule is no longer implemented here. It was extracted into
[**citation-firewall**](../citation-firewall), a standalone MIT package with no
financial-risk vocabulary in it, and this project is its first customer —
`src/verify/evidence.py` is now a thin adapter that translates between the library's
*claims and spans* and this project's *risk labels and evidence spans*. The regression
test above still runs here, through the real dependency, because it protects the wiring
as well as the algorithm. Not on PyPI yet, so it is a path dependency
(`[tool.uv.sources]` in `pyproject.toml`) that becomes a version pin on publish.

**Consequence, stated plainly:** the measured verification rate will be *lower* than
fuzzy matching would report. That lower number is the honest one, and it is not
comparable to systems using a fuzzy threshold.

## The source registry, and what checking it revealed

40 tier-1 rows in [`config/sources.toml`](config/sources.toml) — central banks,
regulators, and filings; 35 enabled, 33 verified end-to-end. Each row carries a
`robots_ok` verdict and a ToS URL, both **measured against the live site**, not asserted:

```bash
python -m src.ingest.verify_sources config/sources.toml
```

The first pass over 48 rows written from memory **passed 9**. Feed paths move, ToS pages
move faster, and a registry that has drifted reads as verified when it is not. Two
findings survived into the design ([`docs/source-verification.md`](docs/source-verification.md)):

- **BIS advertises a dozen RSS feeds under `/doclist/` and disallows `/doclist/` in its
  own `robots.txt`.** The feeds return 200; we do not fetch them. All four BIS rows sit
  in the registry as `robots_ok = false, enabled = false` — including central bankers'
  speeches, which was the widest-coverage feed in the file. That is the cost of the rule,
  paid rather than routed around.
- **An unthrottled 40-source verification pass is enough to get hard-blocked by SEC**
  (`403 Request Rate Threshold Exceeded`, on every path, for minutes afterwards). FR-102's
  per-domain token bucket is load-bearing, not a nicety. The two SEC rows are the 2 of 35
  still unverified: their feeds return 200, their ToS links are blocked by that same
  limiter, and the gap is recorded rather than rounded away.

The rule those two produced is
[ADR-0004](docs/adr/0004-compliance-gates-source-inclusion.md): robots.txt wins over
content value, and the verdict is measured rather than declared.

The crawler declares itself and never impersonates a browser, so nine publishers that
answer a declared bot with `403` — including the IMF and the New York Fed — are simply
absent. Four more publish working feeds but have no terms page that resolves; a guessed
compliance link is worse than a missing source, so those are absent too. Every exclusion
is listed with its reason.

## Design commitments

- **Closed taxonomy.** 18 risk codes; free-text labels are rejected at validation. A
  closed set is what makes output trendable.
- **Drop, don't downgrade.** A label whose evidence fails verification is removed and
  counted as a hallucination — never kept with lower confidence.
- **Escalate on heavy fabrication.** Losing more than **40%** of a document's labels
  means the model misread the document, not one sentence of it. That document goes to a
  stronger model. The threshold is `ESCALATION_DROP_RATE` in
  [`src/extract/escalation.py`](src/extract/escalation.py) — policy, deliberately kept
  out of both the verifier and the extracted library, which only report the rate.
- **Local-first.** Runs on `docker compose` plus Ollama on Apple Silicon. Real AWS CDK
  lives in the repo and is deployed once to prove it works, then torn down
  ([ADR-0002](docs/adr/0002-local-first-with-real-cdk.md)) — a reviewer must be able to
  run this, and a live cloud deployment does not let them.

## Running what exists

Clone [`citation-firewall`](../citation-firewall) as a sibling directory first — until it
is published it resolves by path, and `uv` picks it up from `[tool.uv.sources]`.

```bash
uv venv --python 3.13 && uv pip install -e ".[dev]"
.venv/bin/python -m pytest tests/ -q

ollama serve &            # if not already running
ollama pull gemma3:4b     # 3.3 GB
```

Gemma 3 4B is confirmed working: valid structured JSON on the first attempt, ~9s per
extraction on an M4. 4B is deliberate for now — get the pipeline correct where
iteration takes seconds, then measure 12B against it on cost-per-document.

## Vocabulary

Terms here are precise and some are easily conflated — `confidence` is about the model,
`materiality` is about the world; `trust weight` is a property of the source, set by a
human. See [`CONTEXT.md`](CONTEXT.md).
