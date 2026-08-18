"""Recorded-shape HTML fixtures shared by the dedup and fetch tests.

Not a network recording — hand-written pages in the shape real ones arrive in, because
what the tests need to be honest about is the *relationship* between documents, not any
one publisher's markup. `WIRE_A` and `WIRE_B` are one wire story as two sites ran it:
identical body, different headline, different byline, different navigation and footer.
`UNRELATED` is a genuinely different story of similar length and register — the negative
that near-duplicate detection must not swallow.
"""

from __future__ import annotations

# ~490 words. Length matters: SimHash distance tracks the *fraction* of the token weight
# that differs, so a 60-word stub and a real press release are not interchangeable
# fixtures. This is the length a tier-1 release actually arrives at.
WIRE_BODY = """
<p>The Reserve Bank of India kept the policy repo rate unchanged at 6.50 percent on
Friday, the tenth consecutive meeting without a move, and said system liquidity remained
in deficit through the fortnight.</p>

<p>The monetary policy committee voted four to two to hold, with two members arguing for a
25 basis point cut on the grounds that headline inflation has now printed below the four
percent target for three straight months. The stance was retained at neutral.</p>

<p>Governor Das said the committee remained focused on the durable alignment of inflation
with the target, and that transmission of earlier tightening was still working through the
credit channel. He added that the committee would not be guided by any single month of
data and that the balance of risks had not shifted enough to justify a change.</p>

<p>Growth projections for the current financial year were retained at 7.2 percent, with
quarterly estimates of 7.0, 7.3 and 7.1 percent for the remaining quarters. Inflation is
projected at 4.5 percent for the year, unchanged from the previous review.</p>

<p>The central bank also announced a variable rate repo auction of one lakh crore rupees
to address the liquidity deficit, and said it would remain nimble in managing frictional
liquidity pressures arising from advance tax outflows and currency demand ahead of the
festival season.</p>

<p>Bond yields fell three basis points after the announcement, with the benchmark ten-year
settling at 6.78 percent, while the rupee was little changed against the dollar at 83.94.
Banking stocks rose modestly, with the sector index closing 0.6 percent higher.</p>

<p>Economists at three domestic banks said they now expect the first cut in the April
meeting rather than February, citing the committee's language on durable alignment and the
absence of any change to the neutral stance.</p>

<p>The statement also flagged risks from food price volatility, noting that vegetable
prices had risen sharply in the previous two months and that a favourable base effect
would fade by the first quarter of the next financial year. Core inflation excluding food
and fuel remained close to 3.4 percent.</p>

<p>On the regulatory side the Reserve Bank said it would issue draft guidelines on the
securitisation of stressed assets and would extend the deadline for compliance with the
revised liquidity coverage ratio framework by six months, to give banks time to adjust
their deposit mix without disrupting credit supply.</p>

<p>The governor added that foreign exchange reserves stood at a record 704 billion
dollars, that the central bank had no target level for the exchange rate, and that
intervention was confined to smoothing excessive volatility in the currency market.</p>
"""

WIRE_A = f"""<html><head>
<title>RBI holds repo rate steady as liquidity stays in deficit</title>
<meta property="article:published_time" content="2026-08-14T09:30:00+05:30">
</head><body>
<nav>Home | Markets | Economy | Companies | Opinion | Subscribe</nav>
<article>
<h1>RBI holds repo rate steady as liquidity stays in deficit</h1>
<p class="byline">By Our Banking Correspondent, Mumbai</p>
{WIRE_BODY}
</article>
<footer>Copyright 2026 The Wire Desk. All rights reserved. Terms. Privacy. Contact us.</footer>
</body></html>"""

WIRE_B = f"""<html><head>
<title>Indian central bank keeps rates on hold for tenth meeting</title>
</head><body>
<header>MarketWatch India &middot; Sign in &middot; Newsletters &middot; Podcasts</header>
<div class="story">
<h1>Indian central bank keeps rates on hold for tenth meeting</h1>
<p class="dateline">Mumbai, 14 August 2026</p>
{WIRE_BODY}
</div>
<aside>Related: Rupee steady. Most read: Sensex extends rally to fourth session.</aside>
<footer>&copy; 2026 MarketWatch India. Subscribe to our daily markets newsletter.</footer>
</body></html>"""

UNRELATED_BODY = """
<p>The European Central Bank cut its deposit facility rate by 25 basis points to 3.00
percent on Thursday, its fourth reduction this year, and signalled that further easing
would depend on the pace of negotiated wage growth across the euro area.</p>

<p>President Lagarde told reporters the disinflation process was well on track but that
services inflation remained stubbornly close to four percent, driven by wage catch-up in
southern member states. She declined to endorse market pricing for the terminal rate.</p>

<p>Staff projections were revised down for growth in 2026, to 1.1 percent from 1.3
percent, reflecting weaker external demand, a softer outlook for German manufacturing and
the drag from tighter fiscal policy in France and Italy.</p>

<p>The Governing Council repeated that it would follow a data-dependent and
meeting-by-meeting approach and would not pre-commit to any particular rate path. Two
members were reported to have preferred a fifty basis point move.</p>

<p>Bond markets priced a further two cuts by the middle of next year. The euro weakened
half a cent against the dollar during the press conference before recovering, and the
spread between German and Italian ten-year debt narrowed to 118 basis points.</p>

<p>Separately the bank confirmed that reinvestments under the pandemic emergency purchase
programme ended in December and that the balance sheet would continue to shrink passively
through 2027 at a pace of roughly thirty billion euros a month.</p>

<p>Analysts said the decision confirmed a gradual easing cycle rather than a rapid one,
and noted that the council had removed the reference to keeping rates sufficiently
restrictive for as long as necessary from its opening statement.</p>
"""

UNRELATED = f"""<html><head>
<title>ECB cuts deposit rate to 3.00% and points to wages</title>
<meta property="article:published_time" content="2026-08-13T13:45:00Z">
</head><body>
<nav>Home | Markets | Economy | Companies | Opinion | Subscribe</nav>
<article>
<h1>ECB cuts deposit rate to 3.00% and points to wages</h1>
<p class="byline">By Our Frankfurt Correspondent</p>
{UNRELATED_BODY}
</article>
<footer>Copyright 2026 The Wire Desk. All rights reserved. Terms. Privacy. Contact us.</footer>
</body></html>"""


def feed_with(*links: str) -> str:
    items = "".join(
        f"<item><title>Story {i}</title><link>{link}</link>"
        f"<pubDate>Fri, 14 Aug 2026 09:30:00 +0530</pubDate></item>"
        for i, link in enumerate(links)
    )
    return f"<?xml version='1.0'?><rss version='2.0'><channel>{items}</channel></rss>"
