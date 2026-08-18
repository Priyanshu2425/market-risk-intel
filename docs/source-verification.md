# Source verification — 2026-08-14

The registry started as 48 rows written from memory of where central banks and
regulators publish their feeds. Checked against the live web, **9 of 48 passed.**

That is the entire argument for `src/ingest/verify_sources.py` existing, and for the
`robots_ok` and `tos_url` columns being checked rather than declared. A registry that
has drifted from reality is worse than no registry, because it reads as verified.

After correction the file holds **40 rows, 35 enabled**, and the last pass reads:

```
33/35 sources verified, 2 failing
```

The two failures are both SEC, and both are self-inflicted: a day of repeated
verification passes left `sec.gov` returning `403 Request Rate Threshold Exceeded` to
this machine, including on its own privacy page. The SEC feeds themselves returned 200 in
the same pass. Those two ToS links are the one thing in the registry not confirmed today
and need a cold run to close out — stated here rather than rounded up to 35/35.

## What a row has to survive

| Check | Rule |
|---|---|
| Feed resolves | `200`, and for `kind = "rss"` the body contains `<item>` or `<entry>` |
| Feed is not empty | a 200 that parses to zero items is a row that contributes nothing, forever |
| robots.txt permits it | fetched live for our declared agent — not read off the row |
| ToS link resolves | `200`. A compliance claim nobody can open is not a compliance claim |

## Two findings worth keeping

**BIS advertises RSS it forbids you to fetch.** `bis.org/rss/` lists a dozen feeds, all
under `/doclist/`. `bis.org/robots.txt` contains `Disallow: /doclist/`. The feeds return
200 and we do not fetch them. The four BIS rows are kept in the registry with
`robots_ok = false, enabled = false` — including central bankers' speeches, which was the
widest-coverage single feed in the whole registry. Losing it is the real cost of
honouring robots.txt, and it is recorded rather than quietly worked around. A
listing-page reader over `/press/`, which robots.txt does allow, is the route back in.

**SEC rate-limits an unthrottled verification pass into a hard block.** Two sequential
requests per source across 40 sources was enough for `sec.gov` to start returning
`403 Request Rate Threshold Exceeded` on every path, including its own privacy page, and
to keep doing so for several minutes after the pass ended. FR-102's per-domain token
bucket is not a nicety. The verifier now spaces requests, which is politeness, not rate
limiting — the fetcher still needs the real thing.

Also worth stating: the crawler declares itself as `MarketRiskIntelBot` and never
disguises itself as a browser. Every 403 below is a host saying no to that declaration,
and the response to a no is to drop the source. Nine publishers were dropped on this
basis rather than worked around.

## Publishers not in the registry, and why

| Publisher | Reason |
|---|---|
| PIB (Ministry of Finance, India) | `403` to a declared bot agent |
| Federal Reserve Bank of New York | `403` on every feed path (*"This type of page is not served"*) |
| IMF — news and blogs | `403 Access Denied` |
| OECD | `403` |
| Banque de France | `403 Unauthorized access` |
| SEC — litigation releases | feed path retired; no replacement found before SEC's rate block |
| Federal Reserve Bank of St. Louis | publishes blog and journal feeds only, no news-release feed |
| World Bank | feed returns `200` with zero items |
| Monetary Authority of Singapore | feed path returns a maintenance page, zero items |
| Hong Kong Monetary Authority | no working feed path found |
| Norges Bank | no working feed path found |
| Deutsche Bundesbank | **five working feeds**, but no site terms/legal page that resolves |
| Bank of Japan | working feed, no resolvable terms page |
| Sveriges Riksbank | working feed, no resolvable terms page |
| CFTC | working feed, terms page `404`s |

The last four are the uncomfortable ones: the content is fetchable and the publisher is
tier-1, but the ToS column would have to be filled with a guess. A guessed compliance
link is worse than an absent source, so they are absent. If someone finds the real legal
page for any of them, the row goes back in unchanged apart from that URL.

Two more are present but switched off, because deleting them invites someone to re-add
them next quarter without re-checking: **EBA** (`robots.txt` disallows the feed path) and
**BIS** (above).

## Re-running it

```bash
python -m src.ingest.verify_sources config/sources.toml
```

Exit status is non-zero if any enabled row fails, so it can gate CI. Expect it to catch
drift — of the 48 original rows, the failures were roughly half dead paths and half
correct paths whose ToS page had moved.
