# Correction queue

76 documents, **59 want a human ruling**. They are ordered by
how much your attention buys — the top of this list decides whether the F1
computed from this set means anything; the bottom is housekeeping.

Every label already verifies: each evidence span is a character-for-character
substring of its document. **What cannot be checked automatically is judgement** —
whether the right code was chosen, and whether a document is really a negative.
That is the whole of what is being asked of you.

Edit `eval/golden/labels/batch*.json`, then re-run:

```bash
.venv/bin/python -m eval.build_golden   # refuses to build if anything breaks
```

---

## 1. Federal Reserve Board requests comment on a proposal to amend its requirements for banks to main

`85eb2ff365b608d1` · fed-press-bcreg · 1 label(s) · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; LOW-CONF (REGULATORY_TIGHTENING); BOUNDARY — dropping this one label makes the document a negative; THIN — 170 words, check it is content and not boilerplate

- `REGULATORY_TIGHTENING` low/structural conf 0.5
  > The proposed amendments would also require banks to incorporate the Financial Crimes Enforcement Network's anti-money laundering priorities into their risk assessment processes.

**The labeller's own doubt:**

> Genuinely close call and my lowest-confidence document. The proposal cuts both ways: new obligations (FinCEN priorities in risk assessments) read as tightening, while 'the Federal Reserve would focus supervision and enforcement activities on significant failures to implement the program' reads as easing. It is also only a proposal for comment, not a final rule. A corrector who calls this administrative prose and marks it is_negative with risks: [] would not be wrong, and I would not argue hard against them. Per CONTEXT.md's ruling on the policy axis, the axis tracks monetary and fiscal stance only, so this prudential rulemaking is carried by REGULATORY_TIGHTENING alone and policy is 0.0.

Read it: `data/documents/2026/08/18/85eb2ff365b608d1/extracted.md`

---

## 2. Multilateralism, Utopia, and the Financial Stability Board

`7d039bc9a7bb6b50` · fsb-news · 2 label(s) · materiality 0.3

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; LOW-CONF (GEOPOLITICAL_ESCALATION, POLICY_UNCERTAINTY)

- `GEOPOLITICAL_ESCALATION` medium/structural conf 0.5
  > The obituary of multilateralism that you often read about highlights withdrawals from international organizations or agreements, strains in the rules-based system of trade, and the breakdown of security arrangements …
- `POLICY_UNCERTAINTY` medium/structural conf 0.55
  > If rules diverge too widely, risk migrates to the path of least resistance.

**The labeller's own doubt:**

> The document I am least settled on. The speech's own thrust is reassuring: the speaker explicitly says the FSB is open for business and that what happened is a change in consensus, not a collapse of cooperation. Against that, it names real geopolitical deterioration and a real mechanism by which regulatory divergence builds vulnerabilities, and the speaker endorses those developments as real and consequential in the sentence immediately after my GEOPOLITICAL_ESCALATION span. Two caveats a corrector should weigh. (1) That span, read alone, is the speaker characterising the 'obituary' others write rather than asserting it himself; I chose it because it is the only sentence that names the developments, and the endorsement follows it, but a stricter reading of speaker fidelity would drop the label. (2) The POLICY_UNCERTAINTY span is conditional ('If rules diverge too widely'), a general mechanism rather than a claim that divergence has occurred. Both confidences are set low to reflect this. risks: [] with materiality around 0.2 is a defensible alternative for the whole document, since it is a speech rather than an event.

Read it: `data/documents/2026/08/18/7d039bc9a7bb6b50/extracted.md`

---

## 3. Federal Reserve issues FOMC statement

`cd22c1d43e70bea1` · fed-press-monetary · 5 label(s) · materiality 0.85

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; LOW-CONF (COMMODITY_SHOCK, POLICY_UNCERTAINTY)

- `INFLATION_SURPRISE` medium/near_term conf 0.65
  > Inflation is elevated, in part reflecting the recent increase in global energy prices.
- `COMMODITY_SHOCK` medium/near_term conf 0.6
  > Inflation is elevated, in part reflecting the recent increase in global energy prices.
- `GEOPOLITICAL_ESCALATION` medium/near_term conf 0.8
  > Developments in the Middle East are contributing to a high level of uncertainty about the economic outlook.
- `LABOUR_MARKET_STRESS` medium/near_term conf 0.7
  > Job gains have remained low, on average, and the unemployment rate has been little changed in recent months.
- `POLICY_UNCERTAINTY` medium/near_term conf 0.6
  > Voting against this action were Stephen I. Miran, who preferred to lower the target range for the federal funds rate by 1/4 percentage point at this meeting; and Beth M. Hammack, Neel Kashkari, and Lorie K. Logan, who …

**The labeller's own doubt:**

> COMMODITY_SHOCK and INFLATION_SURPRISE deliberately share one evidence span: 'Inflation is elevated, in part reflecting the recent increase in global energy prices.' is the ONLY sentence in the statement carrying the energy shock, and it supports both the price-level claim and the commodity cause. The schema permits this (risk codes are unique, spans need not be), but a human may reasonably decide one span cannot justify two labels and drop COMMODITY_SHOCK - that is the label I would sacrifice first. POLICY_UNCERTAINTY is an inference from the dissent pattern rather than an explicit statement: four dissents in two opposite directions is a real signal about the reaction function, but the Committee never says it is uncertain about policy, hence confidence 0.6. INFLATION_SURPRISE is the least-bad code for 'inflation is elevated'; the taxonomy has no plain 'inflation pressure' code, and I flag that the word 'surprise' overstates what the statement actually says - the elevated reading is attributed, not described as unexpected. Growth is +0.1 rather than 0.0 because the document is NOT silent on growth, it is balanced ('expanding at a solid pace' against low job gains and high uncertainty), and 0.0 would wrongly assert silence. Policy is +0.1 for the same reason: rates are on hold, but the dissents reveal an easing bias in the statement, a mild lean toward accommodation. I avoided any span containing the target range because the source writes '3-1/2 to 3-3/4' with non-breaking hyphens.

Read it: `data/documents/2026/08/18/cd22c1d43e70bea1/extracted.md`

---

## 4. Growth and regulation - speech by Andrew Bailey

`03dc4546486dd1ae` · boe-speeches · 3 label(s) · materiality 0.55

**Why it is here:** LOW-CONF (INFLATION_SURPRISE, GEOPOLITICAL_ESCALATION, REGULATORY_EASING)

- `INFLATION_SURPRISE` medium/near_term conf 0.6
  > Inflation hasn’t returned to target, though the evidence we have seen over recent months has tended to reinforce my view that it would otherwise have done so.
- `GEOPOLITICAL_ESCALATION` medium/near_term conf 0.6
  > Shortly afterwards, the Middle East conflict broke out.
- `REGULATORY_EASING` low/structural conf 0.5
  > We are very much open to simplifying and adjusting regulations where needed.

**The labeller's own doubt:**

> Mostly a structural/regulatory speech; the risk content is thin relative to its length. REGULATORY_EASING is the label I am least sure of: Bailey announces capital-regime changes 'to remove some anomalies' and openness to simplification, but the thrust of the speech is a DEFENCE of regulation against the deregulation push, so a human may reasonably drop it. Two things I deliberately did NOT label because no code in the closed 18 fits: (a) the frontier-AI cyber threat to financial stability ('represents a major threat to the security of systems and thus in our world to financial stability') - operational/cyber risk has no code; (b) the fifteen-year decline in UK potential supply growth from 2.8% to 1.3% - this is supply-side, and DEMAND_CONTRACTION would misdescribe it. Credit dimension is positive because Bailey judges UK banks to be in 'good health and resilience' with returns above cost of capital.

Read it: `data/documents/2026/08/18/03dc4546486dd1ae/extracted.md`

---

## 5. Warsh, Semiannual Monetary Policy Report to the Congress

`5405c6a3d0f02dee` · fed-testimony · 1 label(s) · materiality 0.6

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; LOW-CONF (POLICY_UNCERTAINTY); BOUNDARY — dropping this one label makes the document a negative

- `POLICY_UNCERTAINTY` medium/structural conf 0.6
  > The second task force will review the Fed's balance sheet policies, including the ample-reserves regime and the composition of asset holdings.

**The labeller's own doubt:**

> Genuinely hard to score. Much of the text is ceremonial - a tribute to Alan Greenspan, remarks on the Fed's constitutional role - and the economic assessment is upbeat. The one substantive risk signal is that a new Chairman has put the Fed's operating framework, including the ample-reserves balance sheet regime and the inflation framework itself, under formal review; that is POLICY_UNCERTAINTY at a structural horizon. I considered INFLATION_SURPRISE and dropped it: Warsh acknowledges five years of elevated inflation and states the Committee's resolve, but reports no new or surprising inflation data, so the label would describe resolve rather than a surprise. Materiality is high-ish (0.6) despite the single label because a first testimony from a new Fed Chair is closely read for tone. Liquidity is 0.0 rather than negative: the balance sheet regime is named as a review topic, with no directional claim about liquidity conditions.

Read it: `data/documents/2026/08/18/5405c6a3d0f02dee/extracted.md`

---

## 6. Federal Reserve announces the leadership and objectives of its task forces to advance the conduc

`61a7bae109af084a` · fed-press-monetary · 1 label(s) · materiality 0.4

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; LOW-CONF (POLICY_UNCERTAINTY); BOUNDARY — dropping this one label makes the document a negative

- `POLICY_UNCERTAINTY` low/structural conf 0.5
  > Each task force will carefully consider whether policymakers' means and methods, analytical tools and policy approaches can be improved upon.

**The labeller's own doubt:**

> The closest call in the batch, and a human should look at it. Read one way this is a personnel announcement - a list of who sits on which committee - which CONTEXT.md's own example says is trustworthy and irrelevant. Read the other way, the Fed is telling the market that its inflation framework and its balance sheet regime are formally up for revision, which is a real policy-uncertainty signal and the reason I did not mark it a negative. I set severity to low and confidence to 0.5 to reflect that. The evidence span is a quotation from Chairman Kevin Warsh inside a Federal Reserve press release; it is verbatim from the document, but note the speaker is Warsh, not the Board. This document overlaps heavily with 5405c6a3d0f02dee, which announces the same five task forces; they are not near-duplicates but they carry the same signal.

Read it: `data/documents/2026/08/18/61a7bae109af084a/extracted.md`

---

## 7. Reserve Bank of India (Housing Finance Companies) Third Amendment Directions, 2026

`cad1779c185c770d` · rbi-notifications · 1 label(s) · materiality 0.2

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; LOW-CONF (REGULATORY_TIGHTENING); BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_TIGHTENING` low/structural conf 0.5
  > The extant instructions have since been reviewed and it has been decided to issue comprehensive instructions on conduct related matters in recovery of loan dues and engagement of recovery agencies to all NBFCs, …

**The labeller's own doubt:**

> Genuinely uncertain, and I would like a human to confirm. Read one way this is REGULATORY_TIGHTENING: 'comprehensive instructions on conduct related matters' replacing narrower recovery-agent guidelines, extended across NBFCs, is a broader conduct constraint on lenders' collection practices. Read the other way it is pure harmonisation - paragraph 170 is simply replaced by a cross-reference to rules that already exist elsewhere, imposing nothing new in substance. Hence severity low and confidence 0.5. Dropping the label entirely is a defensible correction. My evidence span is long because the short alternatives ('These Directions shall come into effect from January 1, 2027.') carry no directional content. Policy axis is 0.0 by the CONTEXT.md ruling: this is prudential/conduct rulemaking and must not push the macro stance axis. Credit is 0.0 too - constraints on recovery agents could in principle impair HFC recoveries, but the document says nothing about credit quality and inferring it would be my speculation, not the RBI's claim.

Read it: `data/documents/2026/08/18/cad1779c185c770d/extracted.md`

---

## 8. RBI imposes monetary penalty on Fusion Finance Limited

`dfd83f72dff1b48d` · rbi-press-releases · 1 label(s) · materiality 0.15

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; LOW-CONF (REGULATORY_TIGHTENING); BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_TIGHTENING` low/immediate conf 0.5
  > The company failed to put in place a system of periodic review of risk categorisation of accounts, with such periodicity being at least once in six months.

**The labeller's own doubt:**

> Genuine uncertainty here, flagged for the corrector. The penalty is de minimis in market terms and the document is routine enforcement, not a change of rule, so REGULATORY_TIGHTENING is an imperfect fit and I set confidence to 0.5 to say so. A corrector who holds that enforcement of an existing rule is not tightening should convert this to risks: [] with is_negative true; I kept the label because a named supervised entity with a sustained compliance finding is a real supervisory signal about that entity. Note also RBI's own disclaimer that the action does not pronounce on the validity of any transaction.

Read it: `data/documents/2026/08/14/dfd83f72dff1b48d/extracted.md`

---

## 9. PRA Regulatory Digest – July 2026

`e109358696e80fdb` · boe-pra-publications · 1 label(s) · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'arguably'; LOW-CONF (REGULATORY_EASING); BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/structural conf 0.6
  > With the goal of creating an internationally competitive UK market for captives, the PRA and the Financial Conduct Authority (FCA) (the regulators) have developed proposals for a tailored UK captive insurance regime.

**The labeller's own doubt:**

> Mostly administrative roundup prose. One concrete easing survives: the proposed captive insurance regime, which the digest says includes 'proportionately lower capital and reporting requirements'. The chosen span names the regulators and the regime; the shorter bullet quoting the lower capital requirements would carry the easing more directly but reads as an unattributed fragment, so I took the attributed sentence. TWO OPEN DOUBTS. (1) A second candidate for the same code is the 7 July line 'The PRA is clarifying that it could release other systemically important institution (O-SII) buffers in the event of systemic stress.' - arguably the more macro-relevant easing, but it is a contingent clarification about a hypothetical stress rather than an actual loosening; the schema allows each code only once so I could not label both. (2) The sign convention for the policy axis under easing is genuinely underspecified: I read easing as a benign policy environment (+0.2), but a financial-stability reading would call lower capital requirements risk-adverse and score it negative. Please confirm the house convention.

Read it: `data/documents/2026/08/18/e109358696e80fdb/extracted.md`

---

## 10. Federal Reserve issues FOMC statement

`e290aabba3caad80` · fed-press-all · 3 label(s) · materiality 0.85

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; LOW-CONF (RATE_SHOCK); THIN — 192 words, check it is content and not boilerplate

- `INFLATION_SURPRISE` medium/near_term conf 0.8
  > Inflation remains elevated relative to the Committee's 2 percent goal, in part reflecting supply shocks that have driven price increases in certain sectors, including energy.
- `GEOPOLITICAL_ESCALATION` medium/near_term conf 0.7
  > Economic activity is expanding at a solid pace despite elevated uncertainty that owes, in part, to the conflict in the Middle East.
- `RATE_SHOCK` low/near_term conf 0.5
  > Voting against the monetary policy action were Beth M. Hammack, Neel Kashkari, and Lorie K. Logan, who preferred to raise the target range for the federal funds rate by 1/4 percentage point at this meeting.

**The labeller's own doubt:**

> RATE_SHOCK is the label I am least sure of: three dissents for a 25bp hike is a real hawkish tail that markets price, but a quarter-point move is not obviously a 'shock', so I set severity low and confidence 0.5 and a corrector may drop it. I deliberately did NOT add COMMODITY_SHOCK: the energy reference sits inside the same sentence I used for INFLATION_SURPRISE, and splitting one clause across two codes would double-count a single fact. Policy axis is -0.2 rather than 0.0 because the stance is a hold at a restrictive level with an internal tilt toward tightening - the macro stance IS discussed, so 0.0 would be the wrong statement. Liquidity +0.2 from the explicit commitment to ample reserves. Credit 0.0 - the statement says nothing about credit conditions.

Read it: `data/documents/2026/08/18/e290aabba3caad80/extracted.md`

---

## 11. The role of research in Prudential Regulation − speech by David Bailey

`fbb3da1a4064332d` · boe-speeches · 1 label(s) · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'borderline'; LOW-CONF (REGULATORY_EASING); BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/structural conf 0.45
  > One example often cited is the work that informed the reforms to remuneration rules, and in particular removal of the so-called ‘bonus cap’, which was a policy we inherited from the EU.

**The labeller's own doubt:**

> Borderline between a thin positive and a negative, and I want that recorded. The speech opens by disclaiming new policy - 'This is not a presentation of new policy developments' - and is overwhelmingly methodological. I kept a single low-severity REGULATORY_EASING because the removal of the bonus cap is an unambiguous, PRA-attributed relaxation of a prudential constraint, but it is retrospective and already priced, hence confidence 0.45; dropping this label and marking the document a negative is a defensible correction. I considered and rejected using the FPC sentence about 'targeted reforms to the leverage ratio framework and measures to improve buffer usability' as the evidence instead: read on its own that span says 'adjustments', not easing, and evidence should support the label to someone who sees only the span. Policy axis is 0.0 by the CONTEXT.md ruling - this is prudential rulemaking throughout, no monetary or fiscal stance. Growth +0.1 is the pro-growth framing of the SCGO only; the 43%-of-GDP crisis cost is a research estimate about a hypothetical crisis, not a forecast, so it does not push growth negative. The Frontier AI passage is an operational/technology risk with no home in the closed 18 and is left unlabelled.

Read it: `data/documents/2026/08/18/fbb3da1a4064332d/extracted.md`

---

## 12. EBA, EIOPA and ESMA call for enhanced governance and consistent supervision to mitigate ICT risk

`feed6a6cbc4d4c7b` · esma-news · 1 label(s) · materiality 0.3

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; LOW-CONF (REGULATORY_TIGHTENING); BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_TIGHTENING` low/structural conf 0.55
  > The statement underlines that financial entities should have robust governance and risk management frameworks in place to support the effective management and mitigation of cyber risks associated with frontier AI models.

**The labeller's own doubt:**

> Two doubts. (1) The substance of the document is cyber and ICT third-party risk from frontier AI, which has no code in the closed 18 - so the only labellable content is the supervisory expectation-setting itself. (2) REGULATORY_TIGHTENING at only 0.55 confidence because this is a statement, i.e. soft supervisory expectation, not a binding rule change; the tightening reading rests on the expectations plus the reference to 'ongoing and planned DORA oversight activities for critical ICT third-party providers (CTPPs)'. A corrector who holds that a non-binding statement is not tightening should drop this label, in which case the document becomes a negative.

Read it: `data/documents/2026/08/18/feed6a6cbc4d4c7b/extracted.md`

---

## 13. ESMA confirms go-live for weekly commodity derivatives position reporting

`4af3271a80d211ac` · esma-news · 1 label(s) · materiality 0.2

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; BOUNDARY — dropping this one label makes the document a negative; THIN — 122 words, check it is content and not boilerplate

- `REGULATORY_TIGHTENING` low/near_term conf 0.7
  > From this date, market participants will be required to submit weekly position reports in accordance with the updated requirements, technical specifications and validation rules introduced by XML schema version v2.0.

**The labeller's own doubt:**

> Close call. This is the go-live confirmation of an already-announced framework, so it is operational compliance news rather than a market event; materiality is deliberately low. I labelled REGULATORY_TIGHTENING because a new mandatory reporting obligation with a hard date is genuinely a tightening of the reporting perimeter, but a corrector who reads implementation-date confirmations as administrative should feel free to drop this to risks: [] / is_negative true. Horizon near_term (go-live is roughly two weeks after the observed date); immediate is arguable.

Read it: `data/documents/2026/08/18/4af3271a80d211ac/extracted.md`

---

## 14. Jefferson, Navigating Economic Shocks: A Monetary Policymaker’s Perspective

`6a6b911f81d57aa0` · fed-speeches · 6 label(s) · materiality 0.7

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; LOW-CONF (RATE_SHOCK)

- `COMMODITY_SHOCK` high/near_term conf 0.85
  > The resulting spike in the price of oil, shown in figure 1, and related products has lowered real incomes and triggered a worsening of financial conditions more broadly.
- `SUPPLY_CHAIN_DISRUPTION` medium/near_term conf 0.8
  > Global supply chains for oil and other energy-intensive goods have come under stress.
- `GEOPOLITICAL_ESCALATION` medium/near_term conf 0.8
  > While oil prices have declined from the recent peak, considerable uncertainty remains in the region, which may still weigh on economic activity and inflation.
- `INFLATION_SURPRISE` high/near_term conf 0.85
  > The quick succession of shocks raises the risk that inflation becomes entrenched and inflation expectations become unanchored.
- `POLICY_UNCERTAINTY` medium/structural conf 0.7
  > Of course, this energy shock also overlaps with the shock stemming from a significant change to trade policy.
- `RATE_SHOCK` medium/near_term conf 0.6
  > That said, in a scenario where actual inflation does not start to cool down soon, I believe that it could be appropriate to reconsider our current policy stance to ensure we fulfill our commitment to deliver price …

**The labeller's own doubt:**

> RATE_SHOCK is the least certain label: Jefferson only says it 'could be appropriate to reconsider our current policy stance', a conditional hawkish hint rather than a signalled move; a corrector may prefer to drop it or downgrade severity to low. The speech's AI discussion is genuinely two-sided (upward or downward pressure on inflation, r* up or down) and I deliberately attached no risk code to it. LABOUR_MARKET_STRESS was considered and rejected: the speech says unemployment 'is near a level that most observers view as consistent with maximum employment'.

Read it: `data/documents/2026/08/18/6a6b911f81d57aa0/extracted.md`

---

## 15. Bank of Canada maintains the policy rate at 2¼%

`6a7f206b1413d1ee` · boc-press · 7 label(s) · materiality 0.9

**Why it is here:** FLAGGED — labeller wrote 'weakest'; LOW-CONF (LABOUR_MARKET_STRESS)

- `GEOPOLITICAL_ESCALATION` high/immediate conf 0.9
  > The conflict in the Middle East is now in its fourth month.
- `COMMODITY_SHOCK` medium/near_term conf 0.85
  > With global oil prices still elevated—roughly $10 a barrel above our April MPR assumptions—total inflation is expected to hover around 3% in the near term before easing gradually towards 2%.
- `SUPPLY_CHAIN_DISRUPTION` medium/near_term conf 0.8
  > The resulting increases in energy prices and disruptions in global supply chains are weighing on global economic growth and pushing up inflation.
- `POLICY_UNCERTAINTY` high/near_term conf 0.85
  > At the same time, the US administration continues to propose new tariffs and trade policy uncertainty remains elevated.
- `DEMAND_CONTRACTION` medium/immediate conf 0.8
  > In Canada, GDP edged down by 0.1% in the first quarter, weaker than expected at the time of the April MPR.
- `CURRENCY_PRESSURE` low/near_term conf 0.75
  > The Canadian dollar has weakened against the US dollar and other currencies.
- `LABOUR_MARKET_STRESS` low/near_term conf 0.6
  > Employment was up in May, but looking through monthly volatility, employment in Canada is little changed since the start of the year.

**The labeller's own doubt:**

> The most material document in this batch and the most heavily labelled; a corrector should sanity-check whether seven labels is the right density. Two calls to flag. (1) INFLATION_SURPRISE omitted deliberately even though the inflation axis is clearly negative: the document says 'As expected, CPI inflation rose in April, reaching 2.8%' and reports core inflation down to around 2%, so it explicitly frames inflation as anticipated, not as a surprise. The taxonomy has no plain 'inflation pressure' code and I would rather leave the gap than stretch this one; the span 'Governing Council is continuing to look through the war's near-term impact on headline inflation, but will not let higher energy prices become persistent inflation.' is verbatim if a corrector wants the label. (2) LABOUR_MARKET_STRESS is the weakest label I kept — the document reports stagnant employment and 6.6% unemployment as fact but does not call it deterioration; hence severity low and confidence 0.6. policy is -0.1, not 0.0: the Bank is squarely on this axis (a hold at 2.25% with an explicit hawkish guardrail against energy pass-through), so 0.0 would wrongly say the document is silent. liquidity is +0.2 on 'Canadian financial conditions have loosened since the April *Monetary Policy Report*.' (the asterisks are the markdown italics in the source, so the verbatim span includes them) credit is 0.0 — the document genuinely says nothing about credit conditions.

Read it: `data/documents/2026/08/14/6a7f206b1413d1ee/extracted.md`

---

## 16. 2026-06-24 - Quarterly Bulletin 2/2026

`72657df4b28fca04` · snb-monetary-policy · 5 label(s) · materiality 0.7

**Why it is here:** FLAGGED — labeller wrote 'weakest'; LOW-CONF (CURRENCY_PRESSURE)

- `GEOPOLITICAL_ESCALATION` high/near_term conf 0.85
  > The economic outlook globally and for Switzerland remains subject to high uncertainty, above all because the situation in the Middle East is still fragile.
- `SUPPLY_CHAIN_DISRUPTION` high/near_term conf 0.85
  > The closure of the Strait of Hormuz has had a significant impact on companies' purchase prices.
- `COMMODITY_SHOCK` medium/near_term conf 0.8
  > This increase is due to imported inflation, which rose markedly owing to the significantly higher prices for oil products.
- `INFLATION_SURPRISE` medium/near_term conf 0.7
  > Furthermore, inflation is likely to remain elevated for the time being.
- `CURRENCY_PRESSURE` low/near_term conf 0.55
  > If necessary, the SNB has an increased willingness to intervene in the foreign exchange market.

**The labeller's own doubt:**

> CURRENCY_PRESSURE is the weakest label here: 'increased willingness to intervene in the foreign exchange market' is close to standing SNB language, and the report elsewhere says the franc 'depreciated somewhat', which is not the direction the SNB usually worries about. A corrector may reasonably drop it. INFLATION_SURPRISE is scored medium rather than high because Swiss inflation is only 0.6%; the elevated-inflation claim is mainly about the global picture. SUPPLY_CHAIN_DISRUPTION and COMMODITY_SHOCK overlap on the same underlying energy shock but I kept both because the document gives each its own distinct sentence.

Read it: `data/documents/2026/08/18/72657df4b28fca04/extracted.md`

---

## 17. 2026-06-18 - Monetary policy assessment of 18 June 2026

`913d53252ec9ee97` · snb-monetary-policy · 5 label(s) · materiality 0.7

**Why it is here:** FLAGGED — labeller wrote 'weakest'; LOW-CONF (LABOUR_MARKET_STRESS)

- `GEOPOLITICAL_ESCALATION` high/near_term conf 0.85
  > The baseline scenario remains subject to high uncertainty, above all because the situation in the Middle East is still fragile.
- `COMMODITY_SHOCK` medium/near_term conf 0.75
  > For example, raw material prices could turn out to be significantly higher than expected.
- `CURRENCY_PRESSURE` medium/near_term conf 0.7
  > The upward pressure on the Swiss franc could also increase again.
- `POLICY_UNCERTAINTY` medium/near_term conf 0.7
  > Furthermore, US trade policy continues to be a source of uncertainty.
- `LABOUR_MARKET_STRESS` low/near_term conf 0.5
  > Unemployment has risen somewhat since the last monetary policy assessment.

**The labeller's own doubt:**

> I deliberately did NOT label INFLATION_SURPRISE despite inflation rising sixfold: the SNB says 'As expected, inflation has risen since the last monetary policy assessment, from 0.1% in February to 0.6% in May.' - an explicitly anticipated move inside the price-stability range is the opposite of a surprise. Labelling it would be reading the number instead of the sentence. LABOUR_MARKET_STRESS is my weakest label here and a human may reasonably drop it: 'risen somewhat' is a mild statement, hence severity low and confidence 0.5. Policy axis is +0.2 rather than 0.0 because the SNB's own stance is accommodative and supportive ('it supports economic development', 'the SNB's monetary policy will have a supportive effect'); the document also notes key rates being raised in the euro area, which pulls the other way, so a human might argue for 0.0 or +0.1. Inflation axis is negative (risk-adverse direction) because the near-term forecast was revised up and raw-material upside risk is explicit, even though the medium-term view is unchanged.

Read it: `data/documents/2026/08/18/913d53252ec9ee97/extracted.md`

---

## 18. Bowman, Supervision and Regulation

`d2573e81c6e91aa3` · fed-testimony · 2 label(s) · materiality 0.6

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; LOW-CONF (CREDIT_DETERIORATION)

- `REGULATORY_EASING` medium/near_term conf 0.9
  > A broader range of qualifying banks can now use a simple leverage ratio to measure capital adequacy instead of the complex risk-based capital framework.
- `CREDIT_DETERIORATION` low/near_term conf 0.55
  > Additionally, though bank lending to this sector has grown rapidly in recent years, supervisory monitoring and Federal Reserve surveys show that banks have tightened lending standards for NBFIs based on concerns about …

**The labeller's own doubt:**

> REGULATORY_EASING is the dominant and confident label; the whole testimony is a deregulation and tailoring agenda. CREDIT_DETERIORATION is the genuine close call and is scored low severity / 0.55 confidence deliberately: the credit concern is about NBFI counterparties rather than bank asset quality, and Bowman explicitly hedges elsewhere that delinquencies 'remain within historical averages'. A corrector who reads this document as net credit-positive should drop that label; I judged the NBFI underwriting/collateral sentence too explicit to omit. Cyber and AI risk are discussed at length but have no code in the closed taxonomy, so they are unlabelled.

Read it: `data/documents/2026/08/18/d2573e81c6e91aa3/extracted.md`

---

## 19. Transcript of the intervention by Shri Sanjay Malhotra, Governor, Reserve Bank of India during a

`de9ecbd293c78767` · rbi-speeches · 3 label(s) · materiality 0.55

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; LOW-CONF (POLICY_UNCERTAINTY)

- `COMMODITY_SHOCK` medium/near_term conf 0.75
  > Regarding the current energy shock, we have clearly articulated in our MPC resolution of April 2026 that the economy is confronted with a supply shock and it may be prudent to wait and watch the changing circumstances …
- `INFLATION_SURPRISE` medium/near_term conf 0.7
  > We are keeping a close vigil on whether and when the supply shock can become embedded in the general price level that may warrant monetary policy action.
- `POLICY_UNCERTAINTY` low/near_term conf 0.55
  > Summing up, faced with supply shocks and uncertainty, it is important that policy frameworks focused on price stability are flexible enough to allow central banks to look through transitory shocks while remaining agile …

**The labeller's own doubt:**

> Two-thirds of this transcript is conceptual exposition of framework principles; the market-relevant content is paragraphs 14-16 on the current energy shock and the neutral stance. COMMODITY_SHOCK is the one label I am confident in. POLICY_UNCERTAINTY is my weakest: the speech is ABOUT navigating uncertainty rather than announcing an uncertain policy path, and the span I chose is prescriptive advice to central banks generally rather than a statement about RBI's own path - a corrector may reasonably drop it. I deliberately did NOT label RATE_SHOCK from 'We have been transparent and communicated the conditions which will necessitate the tightening of monetary policy' - it is a conditional, and the whole thrust is gradualism and wait-and-watch, so labelling a hike risk would overstate it. Policy axis is -0.1 rather than 0.0: the document is emphatically not silent on stance (neutral since June 2025) and the only directional tilt mentioned is toward tightening, but the magnitude is small because no change was made. Geopolitical -0.2 rests on the Russia-Ukraine reference and 'the global situation is still fluid'.

Read it: `data/documents/2026/08/18/de9ecbd293c78767/extracted.md`

---

## 20. Cook, Economic Outlook

`11c8ecfd3f82c493` · fed-speeches · 4 label(s) · materiality 0.8

**Why it is here:** LOW-CONF (COMMODITY_SHOCK, RATE_SHOCK)

- `INFLATION_SURPRISE` high/near_term conf 0.95
  > Core inflation is also coming in well above what I previously anticipated, driven by core goods prices, which have been increasing at a striking 5 percent annual pace so far this year.
- `GEOPOLITICAL_ESCALATION` medium/near_term conf 0.8
  > One shock is the Middle East conflict, which pushed energy prices higher and is likely to have some follow-on effect on other goods, such as food.
- `COMMODITY_SHOCK` medium/near_term conf 0.6
  > This year, the economy has faced two unanticipated price shocks.
- `RATE_SHOCK` medium/near_term conf 0.55
  > If we do not see signs of disinflation soon, I am prepared to act.

**The labeller's own doubt:**

> Growth dimension is POSITIVE (resilient output, GDP 2.2% forecast, booming productivity) while inflation is strongly negative - a good illustration of why the vector must not be collapsed. RATE_SHOCK is my least certain label: Cook voted to hold rates and declines to predict the path, so this is a hawkish readiness signal rather than an announced move; a human may want to drop it or lower severity to low. COMMODITY_SHOCK is carried by a short but exact sentence naming two unanticipated price shocks; the energy component is spelled out in the adjacent sentence used for GEOPOLITICAL_ESCALATION. I did NOT label ASSET_BUBBLE for the $1.5 trillion data-centre buildout: Cook frames it as an inflationary demand/capex shock, never as a bubble. I did NOT label LABOUR_MARKET_STRESS: she says explicitly that employment risks have diminished and nearly all indicators point to stability, despite the low-hire environment hitting new entrants.

Read it: `data/documents/2026/08/18/11c8ecfd3f82c493/extracted.md`

---

## 21. 2026-08-12 - Swiss National Bank welcomes measures to strengthen ‘too big to fail’ regulations

`57f8a37b788e6733` · snb-press-releases · 1 label(s) · materiality 0.45

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_TIGHTENING` medium/structural conf 0.85
  > The draft version of the Liquidity Ordinance stipulates that systemically important and medium-sized banks must prepare sufficient collateral for accessing liquidity support from central banks.

**The labeller's own doubt:**

> policy axis deliberately 0.0: this is prudential rulemaking, carried by REGULATORY_TIGHTENING, and per the CONTEXT.md ruling it must not also push the macro-stance axis. The small positive liquidity and credit scores reflect the document's own assertion that the measures strengthen system resilience and that the Extended Liquidity Facility arrives in 2027 — a corrector who reads the ruling's anti-double-counting principle as extending beyond the policy axis should zero them. Considered and rejected BANKING_SECTOR_STRESS: 'the crisis at Credit Suisse' is referenced only retrospectively as the motivation for the rules, not as current stress.

Read it: `data/documents/2026/08/18/57f8a37b788e6733/extracted.md`

---

## 22. EBA, EIOPA and ESMA propose amendments to bilateral margin requirements

`5a0d604dbdfb38d7` · esma-news · 1 label(s) · materiality 0.35

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/near_term conf 0.85
  > With the proposed amendments, counterparties would no longer be required to exchange initial margin for either new or existing contracts if they are below the threshold.

**The labeller's own doubt:**

> Severity is awkward for an easing code: severity is defined as how bad the risk is in the world, and this is relief rather than harm, so I used low. Horizon near_term reflects that this is a draft RTS still needing Commission adoption and Parliament/Council scrutiny; a corrector who scores by the durability of the change rather than by when it lands could reasonably say structural. The credit dimension of -0.1 is my inference (less initial margin means more uncollateralised counterparty exposure); the document itself does not say that, so it is the one dimension I would not defend hard.

Read it: `data/documents/2026/08/18/5a0d604dbdfb38d7/extracted.md`

---

## 23. Reserve Bank of India (Non-Banking Financial Companies - Responsible Business Conduct) Third Ame

`72204b08d128e2a1` · rbi-notifications · 1 label(s) · materiality 0.4

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_TIGHTENING` medium/structural conf 0.85
  > The extant instructions have since been reviewed and it has been decided to issue comprehensive instructions on conduct related matters in recovery of loan dues and engagement of recovery agencies to all NBFCs, …

**The labeller's own doubt:**

> policy axis deliberately 0.0: this is conduct/prudential rulemaking, carried by REGULATORY_TIGHTENING, and per the CONTEXT.md ruling it must not also move the macro monetary/fiscal stance axis. credit is -0.1 as a genuinely marginal call — the directions constrain how NBFCs may recover dues (notice periods, device-locking limits, borrower compensation at Rs 250 per hour), which mildly raises recovery friction for the sector, but the document says nothing about credit conditions themselves; a corrector may prefer 0.0. Materiality 0.4 because this binds the whole Indian NBFC and microfinance sector with a hard compliance date, not because it changes the macro picture. Note there is no taxonomy code for the conduct/operational and borrower-data-privacy substance of paragraphs 100U and 100Z (misuse of personal data, harassment) — that is a real gap and it is left unlabelled rather than forced into a code.

Read it: `data/documents/2026/08/18/72204b08d128e2a1/extracted.md`

---

## 24. Federal Reserve Board issues enforcement action with Small Business Bank and announces terminati

`726099a55255edc6` · fed-press-all · NEGATIVE · materiality 0.1

**Why it is here:** FLAGGED — labeller wrote 'closest call'; THIN — 154 words, check it is content and not boilerplate


**The labeller's own doubt:**

> The closest call in my batch. A PCA (Prompt Corrective Action) Directive is issued to an undercapitalised institution, so there IS a real distress signal buried in this listing. I did not label BANKING_SECTOR_STRESS for two reasons: (a) one small Kansas bank is not sector stress, and stretching the code would be exactly the invention the closed taxonomy exists to stop; (b) the document never states the bank is undercapitalised - it only lists 'PCA Directive dated June 29, 2026' as a line item, and the bank name sits on a separate line, so no single verbatim span carries both the institution and the nature of the action. Merging the two lines is forbidden. A human who wants this labelled should use BANKING_SECTOR_STRESS, severity low, horizon immediate, with the span 'PCA Directive dated June 29, 2026' - I judged that span too thin to justify the label. I also did NOT treat the terminations of the BNP Paribas and Community Bankshares orders as REGULATORY_EASING: that code carries prudential RULEMAKING, and closing out individual enforcement matters is not a rule change.

Read it: `data/documents/2026/08/18/726099a55255edc6/extracted.md`

---

## 25. Edited Transcript of the Reserve Bank of India’s Post-Monetary Policy  Press Conference: August 

`923f3fb6e1bcc06f` · rbi-speeches · 4 label(s) · materiality 0.8

**Why it is here:** LOW-CONF (RATE_SHOCK, CURRENCY_PRESSURE)

- `INFLATION_SURPRISE` medium/near_term conf 0.8
  > So, whatever, benign inflation that we were in is, obviously, going forward, is not there.
- `RATE_SHOCK` medium/near_term conf 0.6
  > And if there is any need to recalibrate policy rates because of that, then appropriate action will be taken.
- `CURRENCY_PRESSURE` low/near_term conf 0.6
  > And it will be our endeavour that the trajectory for Rupee remains orderly, and there is no disruptive movement or there is no expectation, you know, self-fulfilling expectations getting built into the exchange rate.
- `POLICY_UNCERTAINTY` medium/near_term conf 0.7
  > Going forward, we really don't know as to how whether they'll be higher, they'll be lower.

**The labeller's own doubt:**

> Speaker attribution is the main hazard in this document: it is a Q&A transcript in which journalists assert far more alarming things than the RBI officials do. Every span above is the Governor's own words. I deliberately did NOT label GEOPOLITICAL_ESCALATION even though West Asia comes up repeatedly, because the escalation claims belong to journalists (Lalatendu Mishra, Saurav Mukherjee, Soumyajit Saha) and the RBI speakers consistently answer with resilience; the geopolitical dimension is set to -0.3 to record the topic without a mis-sourced label. I also rejected BANKING_SECTOR_STRESS: Ekta Suri alleges window-dressing and bad-loan removal, but Malhotra says it is 'not a special concern for us' and DG Swaminathan says the banking and NBFC sector 'is quite resilient'. Labelling stress here would mean quoting the question as if it were the answer, which is exactly the failure this brief warns about. RATE_SHOCK is conditional ('if there is any need to recalibrate') and could reasonably be dropped.

Read it: `data/documents/2026/08/18/923f3fb6e1bcc06f/extracted.md`

---

## 26. Federal Reserve issues FOMC statement

`94826fcab8a05618` · fed-press-monetary · 2 label(s) · materiality 0.85

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; THIN — 156 words, check it is content and not boilerplate

- `INFLATION_SURPRISE` medium/near_term conf 0.85
  > Inflation remains elevated relative to the Committee's 2 percent goal, in part reflecting supply shocks that have driven price increases in certain sectors, including energy.
- `GEOPOLITICAL_ESCALATION` medium/near_term conf 0.8
  > Economic activity is expanding at a solid pace despite elevated uncertainty that owes, in part, to the conflict in the Middle East.

**The labeller's own doubt:**

> The inflation sentence would equally support COMMODITY_SHOCK and SUPPLY_CHAIN_DISRUPTION ('supply shocks ... including energy'). I attached only INFLATION_SURPRISE rather than hang three codes off one clause; a corrector who wants COMMODITY_SHOCK added has a fair case and the same span verifies for it. Growth is +0.5 on 'expanding at a solid pace', strong productivity and capital investment, and job gains keeping pace.

Read it: `data/documents/2026/08/18/94826fcab8a05618/extracted.md`

---

## 27. Reserve Bank of India (Priority Sector Lending – Targets and Classification) Second Amendment Di

`9a5d1fac570f48ff` · rbi-notifications · 1 label(s) · materiality 0.3

**Why it is here:** FLAGGED — labeller wrote 'borderline'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/immediate conf 0.7
  > It has been decided that the following advances extended in India will be excluded from calculation of Adjusted Net Bank Credit (ANBC)

**The labeller's own doubt:**

> Borderline between a real regulatory signal and administrative prose. It is a technical conforming amendment, but its substance is a genuine relaxation for banks: those deposits already carry CRR/SLR exemption and the matching advances now drop out of the PSL base. A corrector who marks this is_negative with risks: [] has a defensible position. I did NOT label CURRENCY_PRESSURE even though the whole FCNR(B)/NRE swap package is plainly aimed at attracting dollar inflows, because this document never says so - that would be inference, not evidence. Per CONTEXT.md's ruling on the policy axis, the prudential change is carried by REGULATORY_EASING alone and policy is 0.0; credit is 0.0 for the same reason, since the document makes no claim about credit conditions themselves. Liquidity is +0.2 for the CRR/SLR exemption and USD-Rupee swap facility the circular recites, which are monetary-liquidity facts rather than the rule change itself.

Read it: `data/documents/2026/08/18/9a5d1fac570f48ff/extracted.md`

---

## 28. June 25, 2026 – Open Meeting

`a49e691fa76525a5` · fdic-latest · NEGATIVE · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; THIN — 185 words, check it is content and not boilerplate


**The labeller's own doubt:**

> The genuinely frustrating one. The underlying subject matter, bank resolution planning and deposit insurance assessments, is material, but the extracted text contains only rulemaking titles, a pointer to materials held elsewhere, and a vote table. Nothing in it establishes direction: 'Resolution Submissions Required' reads as tightening from the title alone, but a proposal can equally narrow the population that must submit, and the assessments proposal could cut either way. Labelling REGULATORY_TIGHTENING here would be inferring policy direction from a heading, so I left risks empty. Materiality is set at 0.25 rather than near zero because the subject matter is real even though the text is thin, which is why my own confidence is only 0.5. If a corrector has the linked materials, this document probably deserves a label that this extraction cannot support.

Read it: `data/documents/2026/08/18/a49e691fa76525a5/extracted.md`

---

## 29. Federal Reserve Board announces final rule that establishes data standards for certain informati

`bab70b4b1299f2ae` · fed-press-bcreg · NEGATIVE · materiality 0.15

**Why it is here:** FLAGGED — labeller wrote 'disagree'; THIN — 135 words, check it is content and not boilerplate


**The labeller's own doubt:**

> A judgement call I want flagged. This IS a final rule, so REGULATORY_TIGHTENING is available and the span 'The Federal Reserve Board on Thursday announced a final rule that establishes data standards for certain information collections submitted to financial regulatory agencies.' would verify. I called it negative because the rule is about reporting interoperability and identifier formats, not about any prudential requirement, capital, liquidity or conduct constraint - it changes the format of data already collected. Reading a data-standards rule as regulatory tightening would make the code mean 'any rulemaking', which destroys its trendability. If a human disagrees the label is REGULATORY_TIGHTENING, severity low, horizon structural. Policy axis stays 0.0 under the CONTEXT.md ruling either way.

Read it: `data/documents/2026/08/18/bab70b4b1299f2ae/extracted.md`

---

## 30. Federal Reserve Board requests comment on a proposal to modernize rules for mutual banking organ

`c86a43cb997c9911` · fed-press-all · 1 label(s) · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/near_term conf 0.85
  > The proposal would modernize the framework and increase flexibility for certain mutual banks to raise capital.

**The labeller's own doubt:**

> Easing is unambiguous in the text. Materiality kept low because the affected population is small: the document itself says more than 90 percent of these institutions hold less than $3 billion in total assets. Horizon is near_term rather than structural because this is a comment-stage proposal, not a final rule; a corrector who scores the eventual rule rather than the proposal would prefer structural.

Read it: `data/documents/2026/08/18/c86a43cb997c9911/extracted.md`

---

## 31. Appointment to the Monetary Policy Board

`df919a2ebba77120` · rba-media-releases · NEGATIVE · materiality 0.1

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; THIN — 142 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Nominated as a negative candidate by title and confirmed. The one reason a corrector might hesitate is that composition of a rate-setting board is not nothing to a rates desk, but this release says nothing about either member's policy leaning, so any policy dimension other than 0.0 would be imported from outside the text.

Read it: `data/documents/2026/08/18/df919a2ebba77120/extracted.md`

---

## 32. Federal Reserve Board requests comment on a proposal to modernize its rule governing the extensi

`e8f7cb2840c6d715` · fed-press-all · 1 label(s) · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/near_term conf 0.85
  > The proposal updates dollar-based thresholds and indexes them to economic growth going forward.

**The labeller's own doubt:**

> Clear easing. Credit dimension set slightly positive because the stated effect is to widen permitted insider lending headroom at community banks; a corrector who reads relaxed insider-lending limits as risk-adverse would flip that axis negative, and I would not argue hard against it. Same comment-stage horizon caveat as the mutual banking proposal in this batch.

Read it: `data/documents/2026/08/18/e8f7cb2840c6d715/extracted.md`

---

## 33. T+1 Settlement: are firms ready for 2027?

`ef790d13880c21e9` · fca-news · 1 label(s) · materiality 0.4

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_TIGHTENING` low/near_term conf 0.75
  > As we move closer to October 2027, we will take an increasingly intrusive approach to our supervision.

**The labeller's own doubt:**

> The most substantive document in the batch, and the one where the closed taxonomy bites hardest. The genuinely material content is operational and settlement-infrastructure readiness - firms unlikely to be ready, settlement failure rates, third-party provider dependency - and NONE of the 18 codes covers operational or settlement risk. SUPPLY_CHAIN_DISRUPTION was considered and rejected: it is a real-economy code and 'settlement chain' is a different thing. POLICY_UNCERTAINTY was considered and rejected: the deadline and requirements are fixed and clearly stated; the uncertainty is about firm readiness, not policy. LIQUIDITY_STRESS was considered and rejected: the only funding comment in the document points the other way ('There was also a reduction in amounts required for clearing purposes.'). So only the explicit supervisory intensification is labelled, which under-represents the document - a human corrector should know that the omission is a taxonomy limit, not an oversight. growth +0.1 reflects the FCA's own framing of T+1 as efficiency-enhancing; policy -0.2 reflects tightening supervision.

Read it: `data/documents/2026/08/18/ef790d13880c21e9/extracted.md`

---

## 34. July 31, 2026 – Notational Vote

`35de4589b119acc6` · fdic-latest · NEGATIVE · materiality 0.15

**Why it is here:** FLAGGED — labeller wrote 'closest call'


**The labeller's own doubt:**

> The closest call among my negatives, flagged for the corrector. The document records approval of two proposed rulemakings, one of which is the FDIC counterpart of the Federal Reserve's Regulation O easing proposal also in this batch, so REGULATORY_EASING is tempting. I rejected it: this text is a vote tally and rule titles with no statement of direction, scope or effect, and no sentence in it could serve as an evidence span for easing or tightening without importing the content of a different document. Materiality is set above my other negatives to record that rulemaking is under way.

Read it: `data/documents/2026/08/18/35de4589b119acc6/extracted.md`

---

## 35. Bank of Canada publishes its 2027 schedule for policy interest rate announcements and other majo

`3c66eae09b982300` · boc-press · NEGATIVE · materiality 0.05

**Why it is here:** FLAGGED — labeller wrote 'uncertain'


**The labeller's own doubt:**

> Clean negative. A publication calendar. It names future rate-announcement dates but says nothing whatsoever about the direction of rates, so labelling RATE_SHOCK or POLICY_UNCERTAINTY here would be exactly the manufactured label LABELLING.md warns against. Mild operational value to a desk that schedules around announcement days; no risk content.

Read it: `data/documents/2026/08/14/3c66eae09b982300/extracted.md`

---

## 36. Barr, Will Artificial Intelligence Broadly Raise Living Standards or Drive Income and Wealth Ine

`3d3461075a5bf584` · fed-speeches · NEGATIVE · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'a corrector'


**The labeller's own doubt:**

> Genuine judgement call, flagged for the corrector. The speech discusses labour displacement at length, but as an explicitly hypothetical scenario, and it states the opposite of a present condition: 'As of right now, there has been little evidence of economy-wide job displacement from AI.' Following the batch-5 precedent that a topic discussed is not a risk asserted, I did not label LABOUR_MARKET_STRESS. If a corrector disagrees, this span is verbatim and available: 'Yet there is some evidence that AI may have made job entry harder for young workers in some job categories.' Dimensions are all 0.0 because the speech is deliberately two-sided on every axis it touches (growth/productivity especially) and takes no directional view; Barr also notes AI policy is 'not within the remit of the Federal Reserve'. Materiality 0.25 rather than near zero: it is a sitting Governor on a structural macro theme, but it carries no monetary-policy or supervisory signal. Also considered and rejected ASSET_BUBBLE on the 'hyperscalers' passage — that is about market power and concentration, not valuations.

Read it: `data/documents/2026/08/18/3d3461075a5bf584/extracted.md`

---

## 37. Bank of Canada maintains policy rate at 2¼%

`4ca8f575f8717aa6` · boc-press · 5 label(s) · materiality 0.85

**Why it is here:** FLAGGED — labeller wrote 'uncertain'

- `GEOPOLITICAL_ESCALATION` high/immediate conf 0.9
  > The Iran war has led to sharply higher energy prices and transportation disruptions, diminishing growth prospects in oil-importing countries and boosting inflation worldwide.
- `COMMODITY_SHOCK` high/near_term conf 0.85
  > Projections for inflation over the next year are revised up because of the jump in energy prices.
- `INFLATION_SURPRISE` medium/near_term conf 0.8
  > CPI inflation will likely rise further in April to about 3%.
- `LABOUR_MARKET_STRESS` medium/near_term conf 0.85
  > The labour market is soft, with subdued employment growth over the past year and job losses in sectors targeted by US tariffs.
- `POLICY_UNCERTAINTY` medium/near_term conf 0.75
  > Consumer and government spending are supporting economic activity, while tariffs and trade uncertainty are weighing on exports and business investment.

**The labeller's own doubt:**

> The most risk-dense document in the batch. Two labels I considered and left out: SUPPLY_CHAIN_DISRUPTION (the 'transportation disruptions' clause is real but sits inside the sentence already used for GEOPOLITICAL_ESCALATION and is mentioned only once) and DEMAND_CONTRACTION (housing activity declined and Q4 2025 contracted, but growth has resumed and GDP is forecast at 1.2% rising to 1.7%, so contraction would overstate it). A human may reasonably add either. POLICY_UNCERTAINTY is attached to US trade/tariff policy, not to Bank of Canada policy, which is stated clearly. Liquidity is set to -0.2 for 'Financial conditions have been volatile'; credit is 0.0 because the document says nothing about credit quality or lending conditions.

Read it: `data/documents/2026/08/18/4ca8f575f8717aa6/extracted.md`

---

## 38. Money Market Operations as on August 15, 2026

`68c5492586563e6a` · rbi-press-releases · NEGATIVE · materiality 0.2

**Why it is here:** FLAGGED — labeller wrote 'a corrector'


**The labeller's own doubt:**

> Important trap flagged for the corrector: every overnight and term market volume in the table reads 0.00 because 15 August 2026 was a Saturday and India's Independence Day, so markets were closed. That is a holiday, NOT a market freeze, and it must not be read as LIQUIDITY_STRESS. The substance runs the other way — a large net absorption and a durable liquidity surplus — so liquidity is scored +0.2 rather than 0.0. A corrector who holds that a pure data table 'says nothing' on any axis could reasonably zero it. No risk label: routine daily statistical publication with no assertion in it.

Read it: `data/documents/2026/08/18/68c5492586563e6a/extracted.md`

---

## 39. Barr, Deregulating in a Financial Boom: What Could Go Wrong?

`692332b2c4fd8fe3` · fed-speeches · 3 label(s) · materiality 0.7

**Why it is here:** FLAGGED — labeller wrote 'a corrector'

- `REGULATORY_EASING` high/structural conf 0.95
  > Over the past year, the Federal Reserve has issued a number of regulatory proposals and made other changes that together considerably weaken bank regulation and supervision.
- `BANKING_SECTOR_STRESS` high/structural conf 0.8
  > Weaker capital rules, weaker liquidity requirements, and weaker supervision expose all of us to increased risks of bank stress, failures, or crises that can harm the economy.
- `CONTAGION_RISK` medium/structural conf 0.7
  > If nonbanks come under stress and must fire sale their assets, this could harm bank portfolios as well.

**The labeller's own doubt:**

> policy axis deliberately 0.0. The whole speech is prudential rulemaking, carried by REGULATORY_EASING; per the CONTEXT.md ruling it must not also move the macro monetary/fiscal stance axis, and this is exactly the 'relaxed capital requirement' case the ruling was written for. Note the sign trap: the risk-adverse direction here is deregulation, so a model that scores policy positive because rules are being loosened has made the error the ruling forbids. Two labels considered and omitted because the condition is asserted only as conditional on a rule change that has not happened yet — the verbatim spans are available if a corrector wants them: LIQUIDITY_STRESS ('I fear that such a reduction would make bank runs more likely or more severe, which could burden deposit insurance funds and potentially threaten financial stability.') and ASSET_BUBBLE ("We're now in a risk-on environment with a booming stock market, robust bank profits, and a deregulatory mindset." — Barr describes a boom and a 'sugar high' but never asserts that asset prices are detached from fundamentals). BANKING_SECTOR_STRESS is prospective rather than current, but Barr asserts it in his own voice as a building vulnerability, which is why it is kept. growth is negative on his net long-run claim even though he concedes a near-term boost.

Read it: `data/documents/2026/08/18/692332b2c4fd8fe3/extracted.md`

---

## 40. Gifts/Business Entertainment/Non-Cash Compensation FAQs

`777d6493e5696512` · finra-latest · NEGATIVE · materiality 0.05

**Why it is here:** FLAGGED — labeller wrote 'a corrector'


**The labeller's own doubt:**

> All three FAQ answers are permissive readings of existing rules, so a case exists for REGULATORY_EASING at low severity. I did not label it: these are USD 100-per-year gift-limit interpretations with no plausible market consequence, and labelling them would be exactly the manufactured label the brief warns against. Flagging it so a corrector can add it if the golden set wants conduct-rule interpretations captured. Dimensions left at 0.0 throughout because a gift-limit FAQ carries no macro policy sentiment.

Read it: `data/documents/2026/08/18/777d6493e5696512/extracted.md`

---

## 41. Strengthening Customer Grievance Redress: The Role of the Internal Ombudsman - Keynote address b

`86ff7d7901ed06d5` · rbi-speeches · NEGATIVE · materiality 0.15

**Why it is here:** FLAGGED — labeller wrote 'disagree'


**The labeller's own doubt:**

> 2,070 words of consumer-protection and conduct exhortation with no macro or prudential risk content. The one genuinely supervisory observation is 'It is observed that a significant proportion of complaints ultimately resolved in favour of customers at the RBI Ombudsman level were not referred to the Internal Ombudsman in the first place. This is a matter of serious concern because it undermines the very purpose of the Internal Ombudsman framework.' I considered REGULATORY_TIGHTENING on the strength of that plus the urging that regulated entities review their processes, and rejected it: a speech is not a rule, no requirement changes here, and consumer-conduct risk is one of the gaps in the closed 18 that earlier labellers correctly left unlabelled. If a human disagrees, the label would be REGULATORY_TIGHTENING, low, structural. Policy axis is 0.0 and not negative: this is conduct supervision, and under the CONTEXT.md ruling prudential/conduct rulemaking never moves the policy axis.

Read it: `data/documents/2026/08/18/86ff7d7901ed06d5/extracted.md`

---

## 42. Bank of Canada maintains the policy rate at 2¼% - Bank of Canada

`89fe5778ed6ba187` · boc-press · 6 label(s) · materiality 0.85

**Why it is here:** FLAGGED — labeller wrote 'uncertain'

- `GEOPOLITICAL_ESCALATION` high/near_term conf 0.9
  > There are still important risks and uncertainties related to the war in the Middle East and US trade policy.
- `COMMODITY_SHOCK` medium/near_term conf 0.85
  > Oil prices are still lower than their peak in April but the situation in the Middle East remains volatile.
- `INFLATION_SURPRISE` medium/near_term conf 0.85
  > CPI inflation rose further to 3.2% in May, mainly because of higher gasoline prices linked to the war in the Middle East.
- `LABOUR_MARKET_STRESS` medium/near_term conf 0.85
  > Labour market conditions have remained soft, reflecting ongoing economic slack.
- `POLICY_UNCERTAINTY` medium/structural conf 0.7
  > Although the Canada-US-Mexico Agreement is now subject to annual reviews, more businesses report they are finding ways to navigate through the uncertainty.
- `CURRENCY_PRESSURE` low/near_term conf 0.75
  > This differential has contributed to the depreciation of the Canadian dollar.

**The labeller's own doubt:**

> POLICY_UNCERTAINTY uses the CUSMA annual-review sentence rather than the Middle East / US trade policy sentence, to keep it from duplicating the GEOPOLITICAL_ESCALATION evidence; the chosen sentence is partly reassuring in tone, which is why severity is medium and confidence only 0.7. DEMAND_CONTRACTION was considered and rejected: growth has resumed, consumer spending is solid, and the weakness is described as past tense. Growth dimension is only mildly positive because 2026 GDP growth is projected at 0.7% with slack still being absorbed.

Read it: `data/documents/2026/08/14/89fe5778ed6ba187/extracted.md`

---

## 43. The PRA will hold a captive insurance industry roundtable

`8d951f4d72900ce5` · boe-pra-publications · NEGATIVE · materiality 0.1

**Why it is here:** FLAGGED — labeller wrote 'arguably'


**The labeller's own doubt:**

> Event logistics, so I treated it as a negative. The underlying CP11/26 proposal, a proportionate regime with tailored capital, reporting, authorisation and supervisory requirements for captives, would arguably be REGULATORY_EASING, and the document does describe it verbatim in one sentence. I did not label it because the document announces a meeting about the consultation rather than any policy decision. If the golden set wants the consultation's substance captured wherever it is mentioned, this becomes REGULATORY_EASING, low severity, near_term. Policy is +0.1 for the proportionate direction.

Read it: `data/documents/2026/08/18/8d951f4d72900ce5/extracted.md`

---

## 44. 9. How long will Treasury operate the SSBCI TA Grant Program and SBOP? [05/11/2026]

`b2bd4e725cabebe4` · treasury-latest · NEGATIVE · materiality 0.15

**Why it is here:** FLAGGED — labeller wrote 'uncertain'


**The labeller's own doubt:**

> This one has more content than the other Treasury FAQ: a statutory rescission of undisbursed funding, a hard cut-off for disbursement requests, and a stated intent to deny extensions. That is a real fiscal wind-down, and I considered whether it belongs under any of the 18 codes. None fits. It is not credit deterioration, not a default event, and not policy uncertainty (the FAQ removes uncertainty rather than creating it). Rather than force it into the nearest code I left risks empty, which is the closed-taxonomy rule working as intended. The small negative growth and policy scores record the restrictive direction without inventing a code. Flagging in case the golden set would prefer DEMAND_CONTRACTION here; I think that would be a stretch for a small-business technical assistance grant programme with a 2030 horizon.

Read it: `data/documents/2026/08/18/b2bd4e725cabebe4/extracted.md`

---

## 45. Vermont – Capital Program Summary

`d613f12f39c4c394` · treasury-latest · NEGATIVE · materiality 0.08

**Why it is here:** FLAGGED — labeller wrote 'a corrector'


**The labeller's own doubt:**

> Descriptive programme documentation, no risk asserted. Credit and growth set to a small POSITIVE 0.1 rather than 0.0 because the document is not silent on those axes - it describes credit and equity support being supplied - but $57.9M in one state is negligible in scale, so the tilt is near zero. A corrector who reads 0.0 as the safer reading on both axes would not be wrong; flagging it as the one judgement call here.

Read it: `data/documents/2026/08/18/d613f12f39c4c394/extracted.md`

---

## 46. Federal Reserve Board's annual bank stress test confirms that large banks are well positioned to

`e6d892751ac73556` · fed-press-bcreg · NEGATIVE · materiality 0.4

**Why it is here:** FLAGGED — labeller wrote 'hardest'


**The labeller's own doubt:**

> The hardest call in my batch, and I want it flagged. Every loss figure here - $708 billion total, $200 billion credit card, 39% CRE decline, 10% unemployment - belongs to a HYPOTHETICAL scenario, not to the world. Labelling CREDIT_DETERIORATION or BANKING_SECTOR_STRESS off those numbers would be reading a stress scenario as a forecast, which is exactly the misreading the golden set should penalise; the document's actual finding is resilience. So risks are empty and is_negative is true. But materiality 0.4 is deliberately higher than the other negatives in this set: stress test results and the accompanying capital requirements are genuinely market-relevant for bank capital return, so 'no risk label' and 'nobody cares' are not the same thing here. If the convention is that is_negative must pair with low materiality, this document breaks it and a human should decide which field gives. I also considered REGULATORY_EASING for 'today's results will not impact large bank capital requirements' and rejected it: holding requirements in place is not a loosening, and the decision was previously announced rather than made here. Credit +0.3 reflects the confirmed resilience, not an easing of credit conditions in the economy.

Read it: `data/documents/2026/08/18/e6d892751ac73556/extracted.md`

---

## 47. The AI boom: rational enthusiasm or the next dot-com bubble?

`ea06e9928a673edf` · ecb-blog · 3 label(s) · materiality 0.8

**Why it is here:** FLAGGED — labeller wrote 'uncertain'

- `ASSET_BUBBLE` high/near_term conf 0.9
  > We argue that economic research on past technological revolutions points to a worrisome conclusion: a correction of current stock market valuations is likely.
- `CONTAGION_RISK` high/near_term conf 0.85
  > euro area and US stock markets have historically been very highly correlated, meaning that a US correction will not leave the euro area unaffected
- `LIQUIDITY_STRESS` high/near_term conf 0.75
  > A sharp correction can force funds to sell assets to meet redemptions

**The labeller's own doubt:**

> The most material document in this batch. Three labels, all directly stated rather than inferred. Two further hazards were left unlabelled because no code fits cleanly: the post's warning that there is 'markedly less room to cut interest rates or use fiscal policy to cushion the fallout' is constrained policy space rather than POLICY_UNCERTAINTY, and its single conditional clause about effects on euro area hiring is too thin to support LABOUR_MARKET_STRESS. Horizons are all near_term because the post insists the exact timing is unknowable in advance; a corrector preferring structural for a valuation cycle would be reasonable. Credit at -0.1 rests only on the passing reference to financing conditions.

Read it: `data/documents/2026/08/18/ea06e9928a673edf/extracted.md`

---

## 48. Bank of Canada publishes report on  monetary policy framework consultations

`ef4a57fe6cbbb5e3` · boc-press · NEGATIVE · materiality 0.15

**Why it is here:** FLAGGED — labeller wrote 'defensible'


**The labeller's own doubt:**

> A process document about a consultation, not a policy decision or an economic assessment; the three bulleted questions are research framing, not Bank forecasts, so I did not read the 'more adverse supply shocks' bullet as a COMMODITY_SHOCK or INFLATION_SURPRISE claim. Inflation is -0.1 rather than 0.0 because the document is manifestly not silent on inflation - it reports Canadians' concerns about the high cost of living - but the signal is public sentiment rather than an outlook, hence the small magnitude. A corrector who reads 0.0 as 'no inflation OUTLOOK stated' would be defensible. Policy axis is 0.0: a framework renewal consultation carries no change in monetary stance, and support for the existing 2% target is continuity.

Read it: `data/documents/2026/08/14/ef4a57fe6cbbb5e3/extracted.md`

---

## 49. Ayman M. Al-Sayari appointed FSB’s Regional Engagement Chair

`002e699ad5693ecd` · fsb-news · NEGATIVE · materiality 0.05

**Why it is here:** THIN — 199 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Nominated as a negative candidate by title and confirmed as one on reading. Crypto-assets, stablecoins and cross-border payments appear only as a description of the FSB's existing workstreams, not as a claim about any hazard.

Read it: `data/documents/2026/08/18/002e699ad5693ecd/extracted.md`

---

## 50. Green notice 2026/02

`28640ff4b877a2dd` · boe-news · NEGATIVE · materiality 0.08

**Why it is here:** THIN — 170 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Considered and rejected both REGULATORY_TIGHTENING and REGULATORY_EASING. Nothing changes: a proposal to REMOVE a statistical return is paused, so the status quo reporting obligation simply continues. A paused deregulation is not a tightening, and an unexecuted removal is not an easing. Pure statistical-collection administration with no prudential or market content.

Read it: `data/documents/2026/08/18/28640ff4b877a2dd/extracted.md`

---

## 51. Press Releases | Official Website of Reserve Bank of India

`5e723e9dbb3c36fc` · rbi-press-releases · NEGATIVE · materiality 0.1

**Why it is here:** THIN — 178 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Negative. The redemption price is mechanically derived from published gold prices, so it carries no view and no risk. Materiality is 0.1 rather than 0.05 only because SGB holders act on the date and price; it is operational information, not a signal. Nothing here supports a COMMODITY_SHOCK label - a redemption price is not a statement about gold price direction.

Read it: `data/documents/2026/08/14/5e723e9dbb3c36fc/extracted.md`

---

## 52. Bowman, Supervision and Regulation

`8fa364ce493a6b26` · fed-testimony · 1 label(s) · materiality 0.6

**Why it is here:** BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` medium/structural conf 0.85
  > We recently proposed changes to the community bank leverage ratio to provide community banks greater flexibility and optionality in their capital framework while preserving safety and soundness and the capital strength …

**The labeller's own doubt:**

> One label, but it is the spine of the testimony: essentially every regulatory item Bowman lists moves in the easing direction (CBLR flexibility, new mutual-bank capital options, streamlined M&A and de novo chartering, EGRPRA elimination of burdensome rules, eSLR relief, G-SIB surcharge refinement, ending reputational risk in supervision). I chose the CBLR sentence because it is the most concrete proposed rule change; 'We are in the process of conducting our third Economic Growth and Regulatory Paperwork Reduction Act (EGRPRA) review to eliminate outdated, unnecessary, or overly burdensome rules.' is an equally good alternative span. POLICY AXIS IS DELIBERATELY 0.0: this is entirely prudential rulemaking, and Bowman explicitly says she is in the FOMC blackout period and will not discuss monetary policy, so scoring the easing agenda as policy-positive would double-count the same fact already carried by REGULATORY_EASING - the exact error the CONTEXT.md ruling forbids. Two things I deliberately left unlabelled: (a) 'nonbank financial institutions continue to increase their share of the total lending market... without facing the same capital, liquidity, and other prudential standards' - a genuine regulatory-arbitrage/shadow-banking concern that Bowman frames as competition rather than risk, and which CONTAGION_RISK would misdescribe; (b) 'the capital treatment of mortgages and mortgage servicing assets under the U.S. standardized approach has resulted in banks reducing their participation in this important lending activity, potentially curtailing access to mortgage credit' - this is credit SUPPLY narrowing, and CREDIT_DETERIORATION means deteriorating credit quality, so I did not stretch it. Credit and liquidity dimensions are positive on the strength of the Supervision and Regulation Report summary, not negative.

Read it: `data/documents/2026/08/18/8fa364ce493a6b26/extracted.md`

---

## 53. Minutes of the Federal Open Market Committee, March 17–18, 2026

`af987b39b0d986ed` · fed-press-monetary · NEGATIVE · materiality 0.1

**Why it is here:** THIN — 124 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Clean negative and a good one for the set. The underlying FOMC minutes are highly material, but THIS document is only the announcement that they exist - all six axes are genuinely silent, not balanced. A model that scores policy or growth here is labelling the title rather than the text. Materiality 0.1, confidence 0.9: the document is trivially clear, which is precisely the high-confidence / low-materiality case CONTEXT.md flags.

Read it: `data/documents/2026/08/18/af987b39b0d986ed/extracted.md`

---

## 54. Artificial Intelligence Consortium minutes – June 2026

`b01d2e24e19e7c21` · boe-news · 1 label(s) · materiality 0.3

**Why it is here:** BOUNDARY — dropping this one label makes the document a negative

- `CONTAGION_RISK` medium/structural conf 0.65
  > The workshop examined how increased automation, speed, and reliance on shared technical dependencies may amplify operational risks and create common points of failure across firms.

**The labeller's own doubt:**

> Close to a negative and treated as near-negative in scoring: materiality 0.3, all six dimensions 0.0. It announces no policy, no data and no market event, but it does carry an explicit, sourced financial-stability contagion analysis, so CONTAGION_RISK is labelled at moderate confidence. This is prospective analysis by a consultative body, not observed stress - severity medium and horizon structural reflect that. I rejected SUPPLY_CHAIN_DISRUPTION for the AI-provider concentration discussion (that code is about goods and inputs, and stretching it to third-party technology dependency would be inventing coverage) and LABOUR_MARKET_STRESS for the AI skills-gap discussion (a sectoral talent shortage is not macro labour stress).

Read it: `data/documents/2026/08/18/b01d2e24e19e7c21/extracted.md`

---

## 55. Agencies issue joint statement on handling of highly sensitive information during bank examinati

`c65515efea12106a` · fed-press-bcreg · NEGATIVE · materiality 0.12

**Why it is here:** THIN — 199 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Deliberately empty. The only hazard discussed is cybersecurity/confidentiality of supervisory information, which has no member in the closed 18-code taxonomy. REGULATORY_TIGHTENING was considered and rejected: the enhanced procedures bind the agencies' own handling of data, not banks' regulatory obligations.

Read it: `data/documents/2026/08/18/c65515efea12106a/extracted.md`

---

## 56. FSB Regional Consultative Group for Sub-Saharan Africa meets in Mauritius

`c836af17feaba1b4` · fsb-news · NEGATIVE · materiality 0.08

**Why it is here:** THIN — 126 words, check it is content and not boilerplate


**The labeller's own doubt:**

> The bulleted agenda items name risk topics ('global and regional financial vulnerabilities', 'vulnerabilities from extreme weather events') but the document only says they were discussed. An agenda item is not an assertion that the risk is present or worsening, so no risk label. All six dimensions 0.0 deliberately: the document takes no position on any axis.

Read it: `data/documents/2026/08/18/c836af17feaba1b4/extracted.md`

---

## 57. Agencies publish resolution plan feedback letters for certain domestic and foreign banking organ

`c8e21a9a44d2b797` · fed-press-bcreg · NEGATIVE · materiality 0.2

**Why it is here:** THIN — 150 words, check it is content and not boilerplate


**The labeller's own doubt:**

> A negative by result rather than by triviality: the document is about systemically important banks but its finding is a clean bill of health, so there is no risk to label. Note that a careless reader could label BANKING_SECTOR_STRESS off the phrase 'material financial distress or failure' - that phrase is the statutory definition of what a living will must plan for, not a statement that distress is occurring, and using it as evidence would attribute a claim the agencies did not make. Credit axis is +0.2 (mildly reassuring on large-bank resolvability) rather than 0.0; a human could argue 0.0 since resolvability is not strictly a credit statement, but 0.0 would assert the document is silent on bank soundness, which it is not.

Read it: `data/documents/2026/08/18/c8e21a9a44d2b797/extracted.md`

---

## 58. Minutes of the Federal Open Market Committee, January 27–28, 2026

`d40e2a887de7bcf3` · fed-press-monetary · NEGATIVE · materiality 0.05

**Why it is here:** THIN — 124 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Pure administrative publication notice - it announces that the minutes exist, it is not the minutes. Every dimension is 0.0 because the document makes no macro statement at all, not because I could not read it. Confidence is high precisely because the document is unambiguous and trivial.

Read it: `data/documents/2026/08/18/d40e2a887de7bcf3/extracted.md`

---

## 59. Bowman, Supervision and Regulation

`e7e0b286e3a62c7f` · fed-testimony · 1 label(s) · materiality 0.6

**Why it is here:** BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` medium/structural conf 0.85
  > We are currently conducting our third Economic Growth and Regulatory Paperwork Reduction Act (EGRPRA) review to eliminate outdated, unnecessary, or overly burdensome rules.

**The labeller's own doubt:**

> One label for a long document, on purpose. The testimony is a sustained programme of prudential loosening - EGRPRA, SLR recalibration as a backstop, community bank leverage ratio flexibility, higher statutory thresholds, ending reputational risk in exams - and the closed taxonomy carries all of that in the single code REGULATORY_EASING; emitting it once is the schema's rule (duplicate codes are unstorable) and splitting it would be worse. Per the CONTEXT.md ruling the policy axis is 0.0: this is prudential rulemaking end to end, with no monetary or fiscal stance in it, so pushing the axis positive would double-count the same fact the risk code already carries. One genuine risk in this document has NO code in the closed 18: the migration of lending to non-bank financial institutions 'without facing the same capital, liquidity, and other prudential standards' - that is a shadow-banking/regulatory-arbitrage concern, and CONTAGION_RISK would be a stretch since no transmission channel is described. Same gap for the cybersecurity and operational risks she lists, and for the independent review of the 2023 bank failures. Growth/liquidity/credit are positive because she reports the banking sector's actual condition as strong; she makes no statement about inflation beyond its effect on stale asset thresholds.

Read it: `data/documents/2026/08/18/e7e0b286e3a62c7f/extracted.md`

---
