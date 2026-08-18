"""Measure the evidence-verification rate against a live Ollama. NOT a test.

    .venv/bin/python -m eval.measure_verification_rate

This needs Ollama running with `gemma3:4b`; the test suite deliberately does not. It is
here so the headline number is reproducible rather than quoted from a transcript.

Five documents written by hand, standing in for the strata the golden set will cover: two
central-bank-style statements, a regulator notice, a news item, and a deliberate negative
(an appointment notice) that contains no material risk. They are NOT a golden set — n is
tiny, they were written by the same person who wrote the prompt, and they measure
fabrication only. Risk-label correctness needs the 60-document set and a pre-labeller that
is not the model under evaluation (ADR-0001).

Prints the rate exactly as it comes out.
"""

from __future__ import annotations

import time
from pathlib import Path

from src.extract.client import PROMPT_VERSION, ExtractionClient
from src.extract.dlq import DeadLetterQueue

CENTRAL_BANK = """Reserve Bank of India — Press Release

Statement on Developmental and Regulatory Policies

The Reserve Bank of India today announced that system liquidity remained in deficit through the fortnight ended 8 August, with the weighted average call rate trading 18 basis points above the repo rate on eleven of the ten trading sessions in the period. Durable liquidity, measured net of government cash balances, stood at a deficit of Rs 1.42 lakh crore.

The Monetary Policy Committee voted 4-2 to keep the policy repo rate unchanged at 6.50 per cent and to retain the stance of withdrawal of accommodation. Two members voted for a 25 basis point increase.

Headline CPI inflation printed at 5.8 per cent in July, above the upper tolerance band for the second consecutive month, driven principally by vegetables and cereals. The Committee observed that the transmission of earlier rate increases to fresh lending rates remains incomplete, and that a further tightening of policy rates cannot be ruled out should food price pressures generalise into core inflation.

Credit growth to the commercial sector moderated to 13.1 per cent year on year from 15.4 per cent in the previous quarter. The Reserve Bank will continue to conduct variable rate repo operations of appropriate size and tenor as warranted.
"""

ECB_STYLE = """European Central Bank — Monetary policy decisions

The Governing Council today decided to lower the three key ECB interest rates by 25 basis points. The deposit facility rate will be reduced to 3.25 per cent with effect from 23 October.

Incoming information on inflation shows the disinflationary process is well on track. Inflation is expected to rise in the coming months before declining to target during the course of next year. Domestic inflation remains high, as wages are still rising at an elevated pace.

The Governing Council noted that the euro area recovery is facing headwinds. Indicators of activity have been weaker than expected, and survey data point to a contraction in manufacturing new orders for the fifth consecutive month. Consumer spending has not recovered as anticipated.

Financing conditions remain restrictive. Bank lending to firms grew at an annual rate of 1.1 per cent, and credit standards for loans to enterprises tightened further in the latest bank lending survey.

The Governing Council is determined to ensure that inflation returns to its two per cent medium-term target in a timely manner and will keep policy rates sufficiently restrictive for as long as necessary.
"""

REGULATOR = """Securities and Exchange Board of India — Circular

Sub: Revision in margin requirements for index derivatives

1. It has been observed that the notional turnover in index options on expiry days has grown disproportionately relative to underlying cash market volumes, and that a substantial share of this activity is concentrated in contracts expiring the same day.

2. Accordingly, and with effect from 20 November, an additional extreme loss margin of 2 per cent shall be levied on all short options contracts on the day of expiry. Stock exchanges shall recalibrate their risk management systems accordingly.

3. The minimum contract size for index derivatives is increased from Rs 5 lakh to Rs 15 lakh for all new contracts introduced after the effective date.

4. Weekly index derivatives contracts shall be limited to one benchmark index per exchange. All other weekly expiries shall be discontinued from 20 November.

5. Members are advised to inform their clients of these changes and to ensure that adequate collateral is collected upfront. Non-compliance shall attract action under the applicable regulations.

This circular is issued in exercise of powers conferred under Section 11(1) of the Securities and Exchange Board of India Act, 1992.
"""

NEWS = """Lira slides to record low as central bank drains reserves

ISTANBUL — The Turkish lira fell to a record low of 41.2 against the dollar on Tuesday, extending its decline for a seventh straight session, after data showed the central bank's net foreign exchange reserves fell by 6.4 billion dollars in the week to 8 August.

Traders said state banks had been selling dollars to slow the depreciation, a practice the central bank has publicly said it has stopped. The currency has lost 19 per cent of its value against the dollar this year.

Yields on the government's ten-year local currency bond rose 140 basis points to 28.7 per cent. The cost of insuring Turkish sovereign debt against default, measured by five-year credit default swaps, widened to 312 basis points from 274 basis points a week earlier.

"Reserves are the binding constraint here, not the policy rate," said one emerging markets strategist at a European bank. "If the drawdown continues at this pace the authorities are looking at a very uncomfortable autumn."

Foreign investors sold a net 890 million dollars of Turkish equities and bonds over the past four weeks, according to central bank data.
"""

NEGATIVE = """Bank of England — Announcement

Appointment of Chief Operating Officer

The Bank of England today announced the appointment of a new Chief Operating Officer, who will take up the post on 1 October. The appointment was made following an open competition run in accordance with the Bank's recruitment policy.

The Chief Operating Officer is responsible for the Bank's technology, property, security and human resources functions, and is a member of the Bank's Executive Committee. The role does not carry responsibility for monetary policy, financial stability policy or prudential supervision.

The appointee joins from the private sector, where they held a senior operations role for six years. They hold a degree in engineering and are a Fellow of the Chartered Institute of Personnel and Development.

The Governor said he was pleased to welcome the new Chief Operating Officer to the Bank and looked forward to working with them.

The Bank's Annual Report will be published in the usual way in July.
"""

DOCS = [
    ("central-bank-rbi", CENTRAL_BANK),
    ("central-bank-ecb", ECB_STYLE),
    ("regulator-sebi", REGULATOR),
    ("news-lira", NEWS),
    ("negative-boe-appointment", NEGATIVE),
]


def main() -> None:
    out_dir = Path(__file__).resolve().parents[1] / "data" / "dlq"
    client = ExtractionClient(dlq=DeadLetterQueue(out_dir))

    total_labels = 0
    total_kept = 0
    wall = []

    print(f"prompt_version = {PROMPT_VERSION}   model = {client.model}\n")

    for doc_id, doc in DOCS:
        t0 = time.perf_counter()
        out = client.extract(doc, document_id=doc_id)
        elapsed = time.perf_counter() - t0
        wall.append(elapsed)

        print("=" * 78)
        print(f"{doc_id}   {elapsed:.1f}s wall   {out.n_attempts} model call(s)")
        if out.dead_lettered:
            print(f"  DEAD-LETTERED: {out.dead_letter.reason}")
            for a in out.dead_letter.attempts:
                print(f"    attempt {a.n} ({a.prompt_version}): {a.errors}")
                print(f"      raw[:300]: {a.raw_output[:300]!r}")
            continue

        s = out.signal
        print(f"  materiality={s.materiality}  confidence={s.confidence}")
        print(f"  dimensions: {s.dimensions.model_dump()}")
        print(f"  summary: {s.summary}")
        print(f"  labels emitted={out.verification.n_total}  kept={len(s.risks)}  "
              f"verification_rate={out.verification_rate:.3f}  escalate={out.escalate}")
        for r in s.risks:
            print(f"    KEPT  {r.risk_code.value} [{r.severity.value}/{r.horizon.value}] "
                  f"conf={r.confidence}")
            print(f"          span: {r.evidence!r}")
        for d in out.dropped:
            print(f"    DROP  {d['risk_code']}  reason={d['_drop_reason']}")
            print(f"          span: {d['evidence']!r}")
        if out.attempts[0].reason != "ok":
            print(f"  (repaired: attempt 1 failed with {out.attempts[0].reason}: "
                  f"{out.attempts[0].errors})")

        total_labels += out.verification.n_total
        total_kept += len(s.risks)

    print("=" * 78)
    rate = total_kept / total_labels if total_labels else float("nan")
    print(f"TOTAL labels emitted: {total_labels}")
    print(f"TOTAL labels kept:    {total_kept}")
    print(f"EVIDENCE-VERIFICATION RATE (micro, over labels): {rate:.4f}")
    print(f"wall clock per extraction: min {min(wall):.1f}s  "
          f"median {sorted(wall)[len(wall)//2]:.1f}s  max {max(wall):.1f}s  "
          f"mean {sum(wall)/len(wall):.1f}s")


if __name__ == "__main__":
    main()
