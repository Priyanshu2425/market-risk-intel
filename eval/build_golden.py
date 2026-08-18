"""Merge the labelled batches into one golden set, and refuse to build a broken one.

The golden set is the reference every risk-label F1 will be scored against, so a defect
here is invisible and permanent: a wrong reference does not fail loudly, it just quietly
scores a correct model as wrong forever. Everything this script checks is therefore a
build-stopping error rather than a warning.
"""

from __future__ import annotations

import json
import pathlib
import sys
from collections import Counter

from src.extract.schema import RISK_CODES, parse_signal
from src.verify.evidence import verify_span

ROOT = pathlib.Path("eval/golden")
OUT = ROOT / "golden_set.json"
SIGNAL_KEYS = ("dimensions", "risks", "materiality", "confidence", "summary")


def main() -> int:
    # The MANIFEST is the set, not the batch files. A batch file is a work order and
    # keeps its rows forever; the manifest is the current selection, and a document that
    # became unfit has to actually leave rather than linger because an old batch still
    # names it. Labels for departed documents are kept on disk — if the extractor
    # improves and the document becomes fit again, its labelling is not redone.
    selected = {d["doc_id"]: d for d in json.loads((ROOT / "manifest.json").read_text())}
    paths = {
        d["doc_id"]: d
        for b in sorted((ROOT / "batches").glob("batch*.json"))
        for d in json.loads(b.read_text())
    }
    departed: list[str] = []

    rows, errors = [], []
    for f in sorted((ROOT / "labels").glob("batch*.json")):
        for row in json.loads(f.read_text()):
            doc_id = row["doc_id"]
            if doc_id in paths and doc_id not in selected:
                departed.append(doc_id)
                continue
            if doc_id not in paths:
                errors.append(f"{f.name}: {doc_id} is not in any batch manifest")
                continue
            meta = paths[doc_id]
            text = (pathlib.Path(meta["path"]) / "extracted.md").read_text()

            try:
                parse_signal(json.dumps({k: row[k] for k in SIGNAL_KEYS}))
            except Exception as exc:  # noqa: BLE001 — any failure here must stop the build
                errors.append(f"{doc_id}: fails the real schema — {exc}")

            for r in row["risks"]:
                if r["risk_code"] not in RISK_CODES:
                    errors.append(f"{doc_id}: {r['risk_code']} is outside the taxonomy")
                v = verify_span(r["evidence"], text)
                if not v.verified:
                    errors.append(f"{doc_id}: span for {r['risk_code']} — {v.reason}")

            # A negative is a document with no risk. The two must never disagree, or the
            # set says one thing to a human reader and another to a scorer.
            if bool(row.get("is_negative")) != (not row["risks"]):
                errors.append(
                    f"{doc_id}: is_negative={row.get('is_negative')} but "
                    f"{len(row['risks'])} risk labels"
                )

            rows.append(
                row | {
                    "source_id": meta.get("source_id"),
                    "title": meta.get("title"),
                    "stratum": meta.get("stratum"),
                    "path": meta["path"],
                }
            )

    seen = Counter(r["doc_id"] for r in rows)
    errors += [f"{d}: labelled {n} times" for d, n in seen.items() if n > 1]
    missing = set(selected) - set(seen)
    errors += [f"{d}: selected but never labelled" for d in sorted(missing)]

    if errors:
        print(f"REFUSING TO BUILD — {len(errors)} problem(s):", file=sys.stderr)
        for e in errors[:25]:
            print(f"  {e}", file=sys.stderr)
        return 1

    if departed:
        print(f"{len(departed)} labelled document(s) left the set as unfit; "
              f"their labels are kept on disk in case the extractor improves\n")
    rows.sort(key=lambda r: r["doc_id"])
    OUT.write_text(json.dumps(rows, indent=2))

    labels = [r for row in rows for r in row["risks"]]
    negatives = sum(1 for r in rows if r["is_negative"])
    print(f"golden set: {len(rows)} documents -> {OUT}")
    print(f"  {len(labels)} risk labels, all spans verified")
    print(f"  {negatives} negatives ({negatives / len(rows):.0%}), "
          f"{len(rows) - negatives} with at least one risk")
    print(f"  {len({r['source_id'] for r in rows})} sources, "
          f"{len({r['risk_code'] for r in labels})} of 18 codes used")
    print("\ncodes by frequency:")
    for code, n in Counter(r["risk_code"] for r in labels).most_common():
        print(f"  {n:>3}  {code}")
    unused = sorted(set(RISK_CODES) - {r["risk_code"] for r in labels})
    print(f"\nnever used ({len(unused)}): {', '.join(unused)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
