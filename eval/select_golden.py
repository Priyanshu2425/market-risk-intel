"""Choose the golden-set documents from the crawled corpus, and say why each was chosen.

WHY THE STRATIFICATION CHANGED
------------------------------
PRD-001 specifies ~20 central bank, ~15 regulator, ~15 news, ~10 deliberate negatives.
The registry contains NO news sources — 18 central bank, 15 regulator, 1 research, 1
filing — because tier-3 wire sources were never added and adding them means the same
robots/ToS verification the original 40 went through, half of which failed on first
contact. Waiting for that would stall the critical path for days.

So the set is re-stratified to the corpus that actually exists, and the gap is recorded
rather than papered over: **this golden set measures central-bank and regulator prose. It
says nothing about how the extractor behaves on wire copy.** That is a real limit on any
F1 computed from it, and it travels with the number.

Negatives are drawn FROM the corpus rather than written, because a synthetic negative
tests the labeller's imagination and a real one tests the extractor. They are documents a
central bank or regulator genuinely published that carry no market risk: appointments,
procedural notices, administrative circulars.

Selection is deterministic — seeded, sorted by document id — so the set can be rebuilt
exactly.
"""

from __future__ import annotations

import json
import random
import tomllib
from collections import defaultdict
from pathlib import Path

from eval.fitness import assess

DOCS = Path("data/documents")
OUT = Path("eval/golden/manifest.json")
SEED = 42

TARGET = {"central_bank": 55, "regulator": 45}
NEGATIVE_TARGET = 12

#: Title fragments that mark a document as administratively routine.
#:
#: FIRST VERSION WAS WRONG AND IS WORTH RECORDING. It included "conference" and
#: "seminar", which pulled in an *Edited Transcript of the RBI Post-Monetary Policy Press
#: Conference* — one of the most materially loaded documents in the corpus — and filed it
#: as a negative. A golden set whose negatives are secretly positives measures nothing.
#:
#: So the list is now narrow enough to be nearly unambiguous, and it only NOMINATES a
#: candidate. Whether a document is genuinely a negative is decided when it is read, by
#: whether it carries any material risk at all — a judgement no title match can make.
NEGATIVE_HINTS = (
    "appoint", "retire", "resign", "obituary", "vacancy", "recruitment",
    "office order", "tender", "corrigendum", "empanel",
)


def load(categories: dict[str, str]) -> list[dict]:
    out = []
    for meta in sorted(DOCS.rglob("meta.json")):
        d = json.loads(meta.read_text())
        md = meta.parent / "extracted.md"
        if not md.exists():
            continue
        text = md.read_text()
        words = len(text.split())
        fit, why = assess(text)
        if not fit:
            # An extraction failure is not a document. Scoring a model on site chrome
            # measures the crawler. This is the ONLY reason a document is excluded —
            # difficulty is never a reason, because the documents a labeller finds hard
            # are the documents the model finds hard, and a set with those stripped out
            # reports a number that cannot be reproduced against a real corpus.
            print(f"  excluded (unfit): {(d.get('title') or d['doc_id'])[:52]} — {why[0]}")
            continue
        d["path"] = str(meta.parent)
        d["words"] = words
        d["category"] = categories.get(d.get("source_id", ""), "?")
        title = (d.get("title") or "").lower()
        d["looks_routine"] = any(h in title for h in NEGATIVE_HINTS)
        out.append(d)
    return out


def main() -> None:
    with open("config/sources.toml", "rb") as fh:
        categories = {r["id"]: r.get("category", "?") for r in tomllib.load(fh)["source"]}
    docs = load(categories)
    rng = random.Random(SEED)

    # Already-labelled documents are kept, not re-drawn. Re-selecting from scratch throws
    # away finished labelling for no reason — and worse, it churns the set, so a metric
    # computed last week is not comparable with one computed today. The set only ever
    # grows, and a document leaves it only by becoming unfit.
    already = set()
    labelled = Path("eval/golden/labels")
    if labelled.exists():
        already = {
            row["doc_id"]
            for f in labelled.glob("batch*.json")
            for row in json.loads(f.read_text())
        }
    fit_ids = {d["doc_id"] for d in docs}
    kept = [d for d in docs if d["doc_id"] in already]
    dropped_unfit = already - fit_ids
    if dropped_unfit:
        print(f"  {len(dropped_unfit)} previously-labelled document(s) are now unfit and leave the set")

    # Candidates only. The stratum says "we expect no material risk here"; the labeller
    # confirms or overturns it, and the confirmed count is what gets reported.
    negatives = [d for d in docs if d["looks_routine"]]
    rng.shuffle(negatives)
    chosen = {
        d["doc_id"]: dict(d, stratum="negative_candidate")
        for d in negatives[:NEGATIVE_TARGET]
    }
    for d in kept:
        chosen.setdefault(d["doc_id"], dict(d, stratum=d["category"]))

    # Spread the rest across SOURCES, not just categories: ten documents from one
    # regulator would measure that regulator's house style, not the extractor.
    by_cat: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for d in docs:
        if d["doc_id"] in chosen:
            continue
        by_cat[d["category"]][d["source_id"]].append(d)

    for category, want in TARGET.items():
        want -= sum(1 for d in chosen.values() if d.get("stratum") == category)
        if want <= 0:
            continue
        buckets = {s: sorted(v, key=lambda x: x["doc_id"]) for s, v in by_cat[category].items()}
        for b in buckets.values():
            rng.shuffle(b)
        deepest = max((len(b) for b in buckets.values()), default=0)
        taken = 0
        # Round-robin by depth: one from every source, then a second from every source,
        # and so on. Bounded by the deepest bucket, so a category with fewer documents
        # than `want` simply contributes what it has instead of spinning.
        for i in range(deepest):
            if taken >= want:
                break
            for source in sorted(buckets):
                if taken >= want:
                    break
                if len(buckets[source]) > i:
                    d = buckets[source][i]
                    chosen[d["doc_id"]] = dict(d, stratum=category)
                    taken += 1
        if taken < want:
            print(f"  NOTE: {category} wanted {want}, corpus had {taken}")

    picked = sorted(chosen.values(), key=lambda d: (d["stratum"], d["doc_id"]))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(picked, indent=2, default=str))

    counts: dict[str, int] = defaultdict(int)
    srcs: dict[str, int] = defaultdict(int)
    for d in picked:
        counts[d["stratum"]] += 1
        srcs[d["source_id"]] += 1
    print(f"selected {len(picked)} documents -> {OUT}")
    for k, v in sorted(counts.items()):
        print(f"  {v:>3}  {k}")
    print(f"\nfrom {len(srcs)} sources; largest single source contributes {max(srcs.values())}")


if __name__ == "__main__":
    main()
