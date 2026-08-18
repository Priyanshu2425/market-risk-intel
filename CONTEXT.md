# Market Risk Intelligence

Turns unstructured financial web content into structured, queryable risk signals where every claim is traceable to the exact sentence that produced it.

Backs PRD-001. Headline metric: **evidence-verification rate** — the share of model-emitted claims whose quoted span genuinely exists in the source text. Automatic, objective, and a direct measure of hallucination.

## Language

### Ingestion

**Source**:
A configured publisher, fetched on a cadence, carrying a `trust_weight` that governs both escalation and aggregate weighting. Curated by hand; never discovered autonomously.
_Avoid_: feed, site, publisher, outlet

**Document**:
One fetched page, stored immutably as both original HTML and extracted markdown. Re-extraction is always possible without re-crawling.
_Avoid_: article, page, item

**Near-duplicate**:
A document whose content substantially repeats one seen in the last 7 days — typically syndicated wire copy. Dropped before enrichment so it cannot inflate signal counts.
_Avoid_: dupe, repost

**Observed at**:
The document's publication time where parseable, else its fetch time. The time axis of every aggregate. Backfilled documents must carry their true publication time — stamping them with the load time would destroy the series.
_Avoid_: timestamp, date, published_at (that is a column; **observed at** is the concept, which falls back)

### Extraction

**Signal**:
The structured record derived from one document — sentiment across six dimensions, materiality, confidence, and a summary. One document yields at most one signal.
_Avoid_: insight, finding, record, alert (an **alert** is downstream and different)

**Dimension**:
One of six independent macro axes (inflation, growth, liquidity, credit, policy, geopolitical), each scored in [−1, 1]. **Sentiment is a vector across dimensions, never a scalar** — collapsing it discards exactly the distinctions an analyst needs.

**Sign: negative is the risk-adverse direction on every axis.** `0.0` is a positive
statement — "this document says nothing about credit" — never a missing value.

**The `policy` axis is the macro policy *stance*, not prudential rulemaking.** This was
underspecified until a golden-set labeller hit it: a capital requirement being relaxed
reads as *supportive* to a macro analyst and as *risk-increasing* to a financial-stability
analyst, and both are defensible, which means the axis was measuring two different things
depending on who scored it. The ruling: the axis tracks monetary and fiscal stance, where
accommodation is positive and withdrawal of accommodation is negative. A change in
prudential rules is carried by the **risk codes** `REGULATORY_TIGHTENING` and
`REGULATORY_EASING`, and must not also be used to push this axis around — doing so
double-counts one fact in two places and makes the axis untrendable.
_Avoid_: category, topic, aspect

**Risk code**:
A member of the fixed 18-item taxonomy. Closed set — free-text risk labels are rejected at validation, because a closed set is what makes the output trendable.
_Avoid_: risk type, tag, label (a **risk label** is the code plus its severity, horizon, confidence, and evidence)

**Evidence span**:
The verbatim quote from the source supporting one risk label. Verified to exist in the source markdown before the record is written; a label whose evidence fails verification is dropped and counted as a hallucination. The matching rule itself lives in the extracted [`citation-firewall`](../citation-firewall/CONTEXT.md) package, where the same text is a general **span** attached to a general **claim**. That vocabulary stops at `src/verify/evidence.py`: an evidence span here always supports a **risk label**, which is narrower than a claim, and nothing downstream of that adapter says "claim".
_Avoid_: quote, citation, excerpt, snippet, span (bare **span** is the library's word; here it is always an **evidence span**)

**Materiality**:
How market-relevant a document is, in [0, 1]. Distinct from **confidence**, which is how sure the model is about its own reading. A confidently-read trivial press release is high confidence, low materiality.

It is also distinct from carrying **no risk labels**, and the two come apart more often than they look like they should. A golden-set labeller hit the case: the Fed's annual stress-test results quote $708bn of losses, but every number belongs to a *hypothetical* scenario, so nothing in the document asserts a risk — and yet the release moves bank valuations. That document correctly has zero risk labels and materiality 0.40. **An empty risk list means "this document asserts no risk", never "this document does not matter."**
_Avoid_: importance, relevance, weight

**Novelty**:
How different a document is from the prior 7 days, derived from embedding similarity. Distinct from near-duplicate detection, which is a hard drop; novelty is a continuous score on documents that survived.

> **Not currently emitted.** Prompt v3 asked the model for a novelty estimate, but a model reading one document in isolation cannot know what the prior 7 days contained — the value was destined to be overwritten by the embedding stage, making it a write-only field wearing a reserved name. It was removed in prompt v4 rather than renamed, because a field called `novelty` that is not novelty would eventually be trended as though it were. The term keeps its definition here, and returns as a real field when the embedding stage computes it.

**Escalation**:
Re-running extraction on a frontier model when the local model's output is low-confidence, the source is high-trust, a label is critical, or too much evidence failed verification. "Too much" is a **drop rate above 0.40** for one document — one bad span is noise, losing more than 40% of a document's labels means the model misread the document. This project's policy, not a property of verification: it lives in `src/extract/escalation.py` as `ESCALATION_DROP_RATE`, and `citation-firewall` deliberately has no notion of it.
_Avoid_: retry, fallback, upgrade

## Flagged ambiguities

- **"sentiment"** — always the six-dimensional vector. There is no single sentiment score in this system, and any request for "the sentiment" needs a dimension named.
- **"confidence" vs "materiality"** — routinely conflated. Confidence is about the model; materiality is about the world.
- **"risk"** — a **risk code** is taxonomy membership; a **risk label** is a code with its attributes attached. Never used bare.
- **"real-time"** — means p50 under 5 minutes from publication, not streaming. The scheduler runs on a 5-minute cadence.
- **"trust weight" vs "confidence"** — trust weight is a property of the source, set by a human, and never changes per document.

## Example dialogue

> **Dev:** Gemma says this RBI statement is `LIQUIDITY_STRESS`, severity high. Do we store it?
>
> **Analyst:** What's the evidence span?
>
> **Dev:** It quoted "system liquidity remained in deficit through the fortnight."
>
> **Analyst:** Is that sentence actually in the document?
>
> **Dev:** ...I assumed so, it's in the model output.
>
> **Analyst:** That's exactly what we don't assume. Check the span is present in the source markdown, character for character, after normalisation. If it isn't there the model invented a quote to justify a label, and the label goes in the bin — however plausible it looks.
>
> **Dev:** Character for character? Not a similarity score?
>
> **Analyst:** No, and that's [ADR-0003](./docs/adr/0003-verbatim-means-exact-substring.md). A fabricated attribution scores about 0.96 on token-set similarity, because every token it invented already appears somewhere in the document. Similarity is structurally blind to *who said it*. Normalisation absorbs encoding noise — quotes, dashes, non-breaking spaces — and nothing else is forgiven.
>
> **Dev:** And if the quote checks out but the label still seems wrong?
>
> **Analyst:** Different problem. Evidence verification catches fabrication, not misjudgement. Misjudgement is what the golden set measures. Two different failure modes, two different instruments — don't expect one to catch the other.
>
> **Dev:** This came from the RBI, so trust weight is 1.0. Does that make materiality high?
>
> **Analyst:** No. Trust weight says we believe the source. Materiality says the market cares. A central bank publishing a staff appointment is trustworthy and irrelevant.
