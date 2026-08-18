# Correction queue

52 documents, **38 want a human ruling**. They are ordered by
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

## 3. Growth and regulation - speech by Andrew Bailey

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

## 4. Warsh, Semiannual Monetary Policy Report to the Congress

`5405c6a3d0f02dee` · fed-testimony · 1 label(s) · materiality 0.6

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; LOW-CONF (POLICY_UNCERTAINTY); BOUNDARY — dropping this one label makes the document a negative

- `POLICY_UNCERTAINTY` medium/structural conf 0.6
  > The second task force will review the Fed's balance sheet policies, including the ample-reserves regime and the composition of asset holdings.

**The labeller's own doubt:**

> Genuinely hard to score. Much of the text is ceremonial - a tribute to Alan Greenspan, remarks on the Fed's constitutional role - and the economic assessment is upbeat. The one substantive risk signal is that a new Chairman has put the Fed's operating framework, including the ample-reserves balance sheet regime and the inflation framework itself, under formal review; that is POLICY_UNCERTAINTY at a structural horizon. I considered INFLATION_SURPRISE and dropped it: Warsh acknowledges five years of elevated inflation and states the Committee's resolve, but reports no new or surprising inflation data, so the label would describe resolve rather than a surprise. Materiality is high-ish (0.6) despite the single label because a first testimony from a new Fed Chair is closely read for tone. Liquidity is 0.0 rather than negative: the balance sheet regime is named as a review topic, with no directional claim about liquidity conditions.

Read it: `data/documents/2026/08/18/5405c6a3d0f02dee/extracted.md`

---

## 5. Federal Reserve announces the leadership and objectives of its task forces to advance the conduc

`61a7bae109af084a` · fed-press-monetary · 1 label(s) · materiality 0.4

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; LOW-CONF (POLICY_UNCERTAINTY); BOUNDARY — dropping this one label makes the document a negative

- `POLICY_UNCERTAINTY` low/structural conf 0.5
  > Each task force will carefully consider whether policymakers' means and methods, analytical tools and policy approaches can be improved upon.

**The labeller's own doubt:**

> The closest call in the batch, and a human should look at it. Read one way this is a personnel announcement - a list of who sits on which committee - which CONTEXT.md's own example says is trustworthy and irrelevant. Read the other way, the Fed is telling the market that its inflation framework and its balance sheet regime are formally up for revision, which is a real policy-uncertainty signal and the reason I did not mark it a negative. I set severity to low and confidence to 0.5 to reflect that. The evidence span is a quotation from Chairman Kevin Warsh inside a Federal Reserve press release; it is verbatim from the document, but note the speaker is Warsh, not the Board. This document overlaps heavily with 5405c6a3d0f02dee, which announces the same five task forces; they are not near-duplicates but they carry the same signal.

Read it: `data/documents/2026/08/18/61a7bae109af084a/extracted.md`

---

## 6. RBI imposes monetary penalty on Fusion Finance Limited

`dfd83f72dff1b48d` · rbi-press-releases · 1 label(s) · materiality 0.15

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; LOW-CONF (REGULATORY_TIGHTENING); BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_TIGHTENING` low/immediate conf 0.5
  > The company failed to put in place a system of periodic review of risk categorisation of accounts, with such periodicity being at least once in six months.

**The labeller's own doubt:**

> Genuine uncertainty here, flagged for the corrector. The penalty is de minimis in market terms and the document is routine enforcement, not a change of rule, so REGULATORY_TIGHTENING is an imperfect fit and I set confidence to 0.5 to say so. A corrector who holds that enforcement of an existing rule is not tightening should convert this to risks: [] with is_negative true; I kept the label because a named supervised entity with a sustained compliance finding is a real supervisory signal about that entity. Note also RBI's own disclaimer that the action does not pronounce on the validity of any transaction.

Read it: `data/documents/2026/08/14/dfd83f72dff1b48d/extracted.md`

---

## 7. PRA Regulatory Digest – July 2026

`e109358696e80fdb` · boe-pra-publications · 1 label(s) · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'arguably'; LOW-CONF (REGULATORY_EASING); BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/structural conf 0.6
  > With the goal of creating an internationally competitive UK market for captives, the PRA and the Financial Conduct Authority (FCA) (the regulators) have developed proposals for a tailored UK captive insurance regime.

**The labeller's own doubt:**

> Mostly administrative roundup prose. One concrete easing survives: the proposed captive insurance regime, which the digest says includes 'proportionately lower capital and reporting requirements'. The chosen span names the regulators and the regime; the shorter bullet quoting the lower capital requirements would carry the easing more directly but reads as an unattributed fragment, so I took the attributed sentence. TWO OPEN DOUBTS. (1) A second candidate for the same code is the 7 July line 'The PRA is clarifying that it could release other systemically important institution (O-SII) buffers in the event of systemic stress.' - arguably the more macro-relevant easing, but it is a contingent clarification about a hypothetical stress rather than an actual loosening; the schema allows each code only once so I could not label both. (2) The sign convention for the policy axis under easing is genuinely underspecified: I read easing as a benign policy environment (+0.2), but a financial-stability reading would call lower capital requirements risk-adverse and score it negative. Please confirm the house convention.

Read it: `data/documents/2026/08/18/e109358696e80fdb/extracted.md`

---

## 8. EBA, EIOPA and ESMA call for enhanced governance and consistent supervision to mitigate ICT risk

`feed6a6cbc4d4c7b` · esma-news · 1 label(s) · materiality 0.3

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; LOW-CONF (REGULATORY_TIGHTENING); BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_TIGHTENING` low/structural conf 0.55
  > The statement underlines that financial entities should have robust governance and risk management frameworks in place to support the effective management and mitigation of cyber risks associated with frontier AI models.

**The labeller's own doubt:**

> Two doubts. (1) The substance of the document is cyber and ICT third-party risk from frontier AI, which has no code in the closed 18 - so the only labellable content is the supervisory expectation-setting itself. (2) REGULATORY_TIGHTENING at only 0.55 confidence because this is a statement, i.e. soft supervisory expectation, not a binding rule change; the tightening reading rests on the expectations plus the reference to 'ongoing and planned DORA oversight activities for critical ICT third-party providers (CTPPs)'. A corrector who holds that a non-binding statement is not tightening should drop this label, in which case the document becomes a negative.

Read it: `data/documents/2026/08/18/feed6a6cbc4d4c7b/extracted.md`

---

## 9. ESMA confirms go-live for weekly commodity derivatives position reporting

`4af3271a80d211ac` · esma-news · 1 label(s) · materiality 0.2

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; BOUNDARY — dropping this one label makes the document a negative; THIN — 122 words, check it is content and not boilerplate

- `REGULATORY_TIGHTENING` low/near_term conf 0.7
  > From this date, market participants will be required to submit weekly position reports in accordance with the updated requirements, technical specifications and validation rules introduced by XML schema version v2.0.

**The labeller's own doubt:**

> Close call. This is the go-live confirmation of an already-announced framework, so it is operational compliance news rather than a market event; materiality is deliberately low. I labelled REGULATORY_TIGHTENING because a new mandatory reporting obligation with a hard date is genuinely a tightening of the reporting perimeter, but a corrector who reads implementation-date confirmations as administrative should feel free to drop this to risks: [] / is_negative true. Horizon near_term (go-live is roughly two weeks after the observed date); immediate is arguable.

Read it: `data/documents/2026/08/18/4af3271a80d211ac/extracted.md`

---

## 10. Jefferson, Navigating Economic Shocks: A Monetary Policymaker’s Perspective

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

## 11. 2026-06-24 - Quarterly Bulletin 2/2026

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

## 12. Bowman, Supervision and Regulation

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

## 13. Cook, Economic Outlook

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

## 14. EBA, EIOPA and ESMA propose amendments to bilateral margin requirements

`5a0d604dbdfb38d7` · esma-news · 1 label(s) · materiality 0.35

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/near_term conf 0.85
  > With the proposed amendments, counterparties would no longer be required to exchange initial margin for either new or existing contracts if they are below the threshold.

**The labeller's own doubt:**

> Severity is awkward for an easing code: severity is defined as how bad the risk is in the world, and this is relief rather than harm, so I used low. Horizon near_term reflects that this is a draft RTS still needing Commission adoption and Parliament/Council scrutiny; a corrector who scores by the durability of the change rather than by when it lands could reasonably say structural. The credit dimension of -0.1 is my inference (less initial margin means more uncollateralised counterparty exposure); the document itself does not say that, so it is the one dimension I would not defend hard.

Read it: `data/documents/2026/08/18/5a0d604dbdfb38d7/extracted.md`

---

## 15. Edited Transcript of the Reserve Bank of India’s Post-Monetary Policy  Press Conference: August 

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

## 16. Federal Reserve issues FOMC statement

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

## 17. Reserve Bank of India (Priority Sector Lending – Targets and Classification) Second Amendment Di

`9a5d1fac570f48ff` · rbi-notifications · 1 label(s) · materiality 0.3

**Why it is here:** FLAGGED — labeller wrote 'borderline'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/immediate conf 0.7
  > It has been decided that the following advances extended in India will be excluded from calculation of Adjusted Net Bank Credit (ANBC)

**The labeller's own doubt:**

> Borderline between a real regulatory signal and administrative prose. It is a technical conforming amendment, but its substance is a genuine relaxation for banks: those deposits already carry CRR/SLR exemption and the matching advances now drop out of the PSL base. A corrector who marks this is_negative with risks: [] has a defensible position. I did NOT label CURRENCY_PRESSURE even though the whole FCNR(B)/NRE swap package is plainly aimed at attracting dollar inflows, because this document never says so - that would be inference, not evidence. Per CONTEXT.md's ruling on the policy axis, the prudential change is carried by REGULATORY_EASING alone and policy is 0.0; credit is 0.0 for the same reason, since the document makes no claim about credit conditions themselves. Liquidity is +0.2 for the CRR/SLR exemption and USD-Rupee swap facility the circular recites, which are monetary-liquidity facts rather than the rule change itself.

Read it: `data/documents/2026/08/18/9a5d1fac570f48ff/extracted.md`

---

## 18. June 25, 2026 – Open Meeting

`a49e691fa76525a5` · fdic-latest · NEGATIVE · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; THIN — 185 words, check it is content and not boilerplate


**The labeller's own doubt:**

> The genuinely frustrating one. The underlying subject matter, bank resolution planning and deposit insurance assessments, is material, but the extracted text contains only rulemaking titles, a pointer to materials held elsewhere, and a vote table. Nothing in it establishes direction: 'Resolution Submissions Required' reads as tightening from the title alone, but a proposal can equally narrow the population that must submit, and the assessments proposal could cut either way. Labelling REGULATORY_TIGHTENING here would be inferring policy direction from a heading, so I left risks empty. Materiality is set at 0.25 rather than near zero because the subject matter is real even though the text is thin, which is why my own confidence is only 0.5. If a corrector has the linked materials, this document probably deserves a label that this extraction cannot support.

Read it: `data/documents/2026/08/18/a49e691fa76525a5/extracted.md`

---

## 19. June 25, 2026 – Closed Meeting

`aa60f2a473f52def` · fdic-latest · NEGATIVE · materiality 0.02

**Why it is here:** FLAGGED — labeller wrote 'arguably'; THIN — 151 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Extraction quality note for the corrector: this document contains no meeting substance at all. The only meeting-specific line is the contact address for further information. My high confidence is confidence that the extracted text says nothing, not confidence about what the closed meeting covered. If the source page did carry an agenda, the extractor lost it, and this document is arguably unfit for the golden set rather than a true negative.

Read it: `data/documents/2026/08/18/aa60f2a473f52def/extracted.md`

---

## 20. Federal Reserve Board requests comment on a proposal to modernize rules for mutual banking organ

`c86a43cb997c9911` · fed-press-all · 1 label(s) · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/near_term conf 0.85
  > The proposal would modernize the framework and increase flexibility for certain mutual banks to raise capital.

**The labeller's own doubt:**

> Easing is unambiguous in the text. Materiality kept low because the affected population is small: the document itself says more than 90 percent of these institutions hold less than $3 billion in total assets. Horizon is near_term rather than structural because this is a comment-stage proposal, not a final rule; a corrector who scores the eventual rule rather than the proposal would prefer structural.

Read it: `data/documents/2026/08/18/c86a43cb997c9911/extracted.md`

---

## 21. Appointment to the Monetary Policy Board

`df919a2ebba77120` · rba-media-releases · NEGATIVE · materiality 0.1

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; THIN — 142 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Nominated as a negative candidate by title and confirmed. The one reason a corrector might hesitate is that composition of a rate-setting board is not nothing to a rates desk, but this release says nothing about either member's policy leaning, so any policy dimension other than 0.0 would be imported from outside the text.

Read it: `data/documents/2026/08/18/df919a2ebba77120/extracted.md`

---

## 22. Federal Reserve Board requests comment on a proposal to modernize its rule governing the extensi

`e8f7cb2840c6d715` · fed-press-all · 1 label(s) · materiality 0.25

**Why it is here:** FLAGGED — labeller wrote 'a corrector'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_EASING` low/near_term conf 0.85
  > The proposal updates dollar-based thresholds and indexes them to economic growth going forward.

**The labeller's own doubt:**

> Clear easing. Credit dimension set slightly positive because the stated effect is to widen permitted insider lending headroom at community banks; a corrector who reads relaxed insider-lending limits as risk-adverse would flip that axis negative, and I would not argue hard against it. Same comment-stage horizon caveat as the mutual banking proposal in this batch.

Read it: `data/documents/2026/08/18/e8f7cb2840c6d715/extracted.md`

---

## 23. T+1 Settlement: are firms ready for 2027?

`ef790d13880c21e9` · fca-news · 1 label(s) · materiality 0.4

**Why it is here:** FLAGGED — labeller wrote 'uncertain'; BOUNDARY — dropping this one label makes the document a negative

- `REGULATORY_TIGHTENING` low/near_term conf 0.75
  > As we move closer to October 2027, we will take an increasingly intrusive approach to our supervision.

**The labeller's own doubt:**

> The most substantive document in the batch, and the one where the closed taxonomy bites hardest. The genuinely material content is operational and settlement-infrastructure readiness - firms unlikely to be ready, settlement failure rates, third-party provider dependency - and NONE of the 18 codes covers operational or settlement risk. SUPPLY_CHAIN_DISRUPTION was considered and rejected: it is a real-economy code and 'settlement chain' is a different thing. POLICY_UNCERTAINTY was considered and rejected: the deadline and requirements are fixed and clearly stated; the uncertainty is about firm readiness, not policy. LIQUIDITY_STRESS was considered and rejected: the only funding comment in the document points the other way ('There was also a reduction in amounts required for clearing purposes.'). So only the explicit supervisory intensification is labelled, which under-represents the document - a human corrector should know that the omission is a taxonomy limit, not an oversight. growth +0.1 reflects the FCA's own framing of T+1 as efficiency-enhancing; policy -0.2 reflects tightening supervision.

Read it: `data/documents/2026/08/18/ef790d13880c21e9/extracted.md`

---

## 24. July 31, 2026 – Notational Vote

`35de4589b119acc6` · fdic-latest · NEGATIVE · materiality 0.15

**Why it is here:** FLAGGED — labeller wrote 'closest call'


**The labeller's own doubt:**

> The closest call among my negatives, flagged for the corrector. The document records approval of two proposed rulemakings, one of which is the FDIC counterpart of the Federal Reserve's Regulation O easing proposal also in this batch, so REGULATORY_EASING is tempting. I rejected it: this text is a vote tally and rule titles with no statement of direction, scope or effect, and no sentence in it could serve as an evidence span for easing or tightening without importing the content of a different document. Materiality is set above my other negatives to record that rulemaking is under way.

Read it: `data/documents/2026/08/18/35de4589b119acc6/extracted.md`

---

## 25. Bank of Canada publishes its 2027 schedule for policy interest rate announcements and other majo

`3c66eae09b982300` · boc-press · NEGATIVE · materiality 0.05

**Why it is here:** FLAGGED — labeller wrote 'uncertain'


**The labeller's own doubt:**

> Clean negative. A publication calendar. It names future rate-announcement dates but says nothing whatsoever about the direction of rates, so labelling RATE_SHOCK or POLICY_UNCERTAINTY here would be exactly the manufactured label LABELLING.md warns against. Mild operational value to a desk that schedules around announcement days; no risk content.

Read it: `data/documents/2026/08/14/3c66eae09b982300/extracted.md`

---

## 26. Bank of Canada maintains policy rate at 2¼%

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

## 27. Gifts/Business Entertainment/Non-Cash Compensation FAQs

`777d6493e5696512` · finra-latest · NEGATIVE · materiality 0.05

**Why it is here:** FLAGGED — labeller wrote 'a corrector'


**The labeller's own doubt:**

> All three FAQ answers are permissive readings of existing rules, so a case exists for REGULATORY_EASING at low severity. I did not label it: these are USD 100-per-year gift-limit interpretations with no plausible market consequence, and labelling them would be exactly the manufactured label the brief warns against. Flagging it so a corrector can add it if the golden set wants conduct-rule interpretations captured. Dimensions left at 0.0 throughout because a gift-limit FAQ carries no macro policy sentiment.

Read it: `data/documents/2026/08/18/777d6493e5696512/extracted.md`

---

## 28. Bank of Canada maintains the policy rate at 2¼% - Bank of Canada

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

## 29. The PRA will hold a captive insurance industry roundtable

`8d951f4d72900ce5` · boe-pra-publications · NEGATIVE · materiality 0.1

**Why it is here:** FLAGGED — labeller wrote 'arguably'


**The labeller's own doubt:**

> Event logistics, so I treated it as a negative. The underlying CP11/26 proposal, a proportionate regime with tailored capital, reporting, authorisation and supervisory requirements for captives, would arguably be REGULATORY_EASING, and the document does describe it verbatim in one sentence. I did not label it because the document announces a meeting about the consultation rather than any policy decision. If the golden set wants the consultation's substance captured wherever it is mentioned, this becomes REGULATORY_EASING, low severity, near_term. Policy is +0.1 for the proportionate direction.

Read it: `data/documents/2026/08/18/8d951f4d72900ce5/extracted.md`

---

## 30. 9. How long will Treasury operate the SSBCI TA Grant Program and SBOP? [05/11/2026]

`b2bd4e725cabebe4` · treasury-latest · NEGATIVE · materiality 0.15

**Why it is here:** FLAGGED — labeller wrote 'uncertain'


**The labeller's own doubt:**

> This one has more content than the other Treasury FAQ: a statutory rescission of undisbursed funding, a hard cut-off for disbursement requests, and a stated intent to deny extensions. That is a real fiscal wind-down, and I considered whether it belongs under any of the 18 codes. None fits. It is not credit deterioration, not a default event, and not policy uncertainty (the FAQ removes uncertainty rather than creating it). Rather than force it into the nearest code I left risks empty, which is the closed-taxonomy rule working as intended. The small negative growth and policy scores record the restrictive direction without inventing a code. Flagging in case the golden set would prefer DEMAND_CONTRACTION here; I think that would be a stretch for a small-business technical assistance grant programme with a 2030 horizon.

Read it: `data/documents/2026/08/18/b2bd4e725cabebe4/extracted.md`

---

## 31. Vermont – Capital Program Summary

`d613f12f39c4c394` · treasury-latest · NEGATIVE · materiality 0.08

**Why it is here:** FLAGGED — labeller wrote 'a corrector'


**The labeller's own doubt:**

> Descriptive programme documentation, no risk asserted. Credit and growth set to a small POSITIVE 0.1 rather than 0.0 because the document is not silent on those axes - it describes credit and equity support being supplied - but $57.9M in one state is negligible in scale, so the tilt is near zero. A corrector who reads 0.0 as the safer reading on both axes would not be wrong; flagging it as the one judgement call here.

Read it: `data/documents/2026/08/18/d613f12f39c4c394/extracted.md`

---

## 32. The AI boom: rational enthusiasm or the next dot-com bubble?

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

## 33. Ayman M. Al-Sayari appointed FSB’s Regional Engagement Chair

`002e699ad5693ecd` · fsb-news · NEGATIVE · materiality 0.05

**Why it is here:** THIN — 199 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Nominated as a negative candidate by title and confirmed as one on reading. Crypto-assets, stablecoins and cross-border payments appear only as a description of the FSB's existing workstreams, not as a claim about any hazard.

Read it: `data/documents/2026/08/18/002e699ad5693ecd/extracted.md`

---

## 34. Press Releases | Official Website of Reserve Bank of India

`5e723e9dbb3c36fc` · rbi-press-releases · NEGATIVE · materiality 0.1

**Why it is here:** THIN — 178 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Negative. The redemption price is mechanically derived from published gold prices, so it carries no view and no risk. Materiality is 0.1 rather than 0.05 only because SGB holders act on the date and price; it is operational information, not a signal. Nothing here supports a COMMODITY_SHOCK label - a redemption price is not a statement about gold price direction.

Read it: `data/documents/2026/08/14/5e723e9dbb3c36fc/extracted.md`

---

## 35. Bank of England Weekly Report 5 August 2026

`7f2eb6aca5f7486b` · boe-publications · NEGATIVE · materiality 0.1

**Why it is here:** THIN — 163 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Pure statistical return with no prose at all. Reserves balances fell about GBP 4.4bn and short-term repo about GBP 5.4bn week on week, but the document makes no claim about that and I will not label a risk off my own arithmetic. All six dimensions are 0.0 deliberately: the document asserts nothing on any axis.

Read it: `data/documents/2026/08/18/7f2eb6aca5f7486b/extracted.md`

---

## 36. Artificial Intelligence Consortium minutes – June 2026

`b01d2e24e19e7c21` · boe-news · 1 label(s) · materiality 0.3

**Why it is here:** BOUNDARY — dropping this one label makes the document a negative

- `CONTAGION_RISK` medium/structural conf 0.65
  > The workshop examined how increased automation, speed, and reliance on shared technical dependencies may amplify operational risks and create common points of failure across firms.

**The labeller's own doubt:**

> Close to a negative and treated as near-negative in scoring: materiality 0.3, all six dimensions 0.0. It announces no policy, no data and no market event, but it does carry an explicit, sourced financial-stability contagion analysis, so CONTAGION_RISK is labelled at moderate confidence. This is prospective analysis by a consultative body, not observed stress - severity medium and horizon structural reflect that. I rejected SUPPLY_CHAIN_DISRUPTION for the AI-provider concentration discussion (that code is about goods and inputs, and stretching it to third-party technology dependency would be inventing coverage) and LABOUR_MARKET_STRESS for the AI skills-gap discussion (a sectoral talent shortage is not macro labour stress).

Read it: `data/documents/2026/08/18/b01d2e24e19e7c21/extracted.md`

---

## 37. Agencies issue joint statement on handling of highly sensitive information during bank examinati

`c65515efea12106a` · fed-press-bcreg · NEGATIVE · materiality 0.12

**Why it is here:** THIN — 199 words, check it is content and not boilerplate


**The labeller's own doubt:**

> Deliberately empty. The only hazard discussed is cybersecurity/confidentiality of supervisory information, which has no member in the closed 18-code taxonomy. REGULATORY_TIGHTENING was considered and rejected: the enhanced procedures bind the agencies' own handling of data, not banks' regulatory obligations.

Read it: `data/documents/2026/08/18/c65515efea12106a/extracted.md`

---

## 38. FSB Regional Consultative Group for Sub-Saharan Africa meets in Mauritius

`c836af17feaba1b4` · fsb-news · NEGATIVE · materiality 0.08

**Why it is here:** THIN — 126 words, check it is content and not boilerplate


**The labeller's own doubt:**

> The bulleted agenda items name risk topics ('global and regional financial vulnerabilities', 'vulnerabilities from extreme weather events') but the document only says they were discussed. An agenda item is not an assertion that the risk is present or worsening, so no risk label. All six dimensions 0.0 deliberately: the document takes no position on any axis.

Read it: `data/documents/2026/08/18/c836af17feaba1b4/extracted.md`

---
