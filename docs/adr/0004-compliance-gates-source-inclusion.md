# Compliance gates source inclusion, and the gate is measured

A source is in the registry only if, checked live: its feed returns content, its
`robots.txt` permits our declared agent, and its terms-of-service link resolves. Failing
any of the three excludes the publisher, regardless of how valuable its content is.

## What happened

48 registry rows were written from knowledge of where central banks and regulators
publish. Checked against the live web, **9 passed.** Dead feed paths and moved ToS pages
in roughly equal measure. Every row had looked authoritative sitting in the file.

Two cases forced the rule to be stated rather than assumed:

**BIS.** `bis.org/rss/` advertises a dozen feeds. Every one lives under `/doclist/`, and
`bis.org/robots.txt` says `Disallow: /doclist/`. The feeds return 200 to anyone who asks.
Central bankers' speeches — the widest-coverage single feed in the registry, aggregating
banks whose own sites block us — sits behind that rule.

**Nine publishers, including the IMF and the Federal Reserve Bank of New York**, answer a
declared bot agent with `403`. Changing the User-Agent string to something browser-shaped
would get their content today.

## The rule

1. **`robots.txt` wins over content value.** BIS is disabled. No exception for a
   200-returning feed, and no exception for a tier-1 publisher.
2. **The agent declares itself and is never disguised.** A `403` to `MarketRiskIntelBot`
   is the publisher saying no. The response to no is to drop the source.
3. **A ToS link that does not resolve is not a compliance record.** Four publishers with
   working feeds — Bundesbank, Bank of Japan, Riksbank, CFTC — are excluded because no
   terms page could be found that returns 200. Filling the column with a plausible-looking
   guess would be worse than the gap.
4. **The verdict is measured, not declared.** `robots_ok` is re-checked live by
   `python -m src.ingest.verify_sources`, and the registry loader refuses to load a row
   that says `robots_ok = false, enabled = true`.

## Considered options

*Recording compliance in a side document* is what the data plan warned against and is
what the `robots_ok` and `tos_url` columns replace: a separate file goes stale silently,
a required column does not.

*Trusting the human-entered verdict* was the original design. The 9-of-48 result is the
argument against it. Registry drift is invisible — a stale row reads exactly like a
verified one.

*Fetching BIS via its allowed `/press/` listing pages* is legitimate and remains open. It
needs a listing-page reader, which does not exist yet; the row stays disabled with that
route named in its notes rather than being deleted.

## Consequences

- Coverage is smaller than a scraper that ignores these rules would achieve, and the gap
  is concentrated in exactly the places that hurt: BIS speeches, the IMF, the New York
  Fed. Every exclusion and its reason is listed in `docs/source-verification.md`.
- Disallowed sources stay in the file as disabled rows, so nobody re-adds them next
  quarter without re-checking.
- Verification is re-runnable and exits non-zero on failure, so it can gate CI. Feed URLs
  will rot; this is the instrument that notices.
- An unthrottled verification pass was enough to get hard-blocked by SEC
  (`403 Request Rate Threshold Exceeded`). FR-102's per-domain token bucket is required
  for the fetcher, not optional politeness.
