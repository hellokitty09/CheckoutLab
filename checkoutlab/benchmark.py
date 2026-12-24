"""Compare end-to-end latency with inline product IDs and a separate discovery call."""
import argparse
import json
from pathlib import Path
from statistics import median
from time import perf_counter

from . import load_catalog
from .agent import shop

TASKS = [
    ("Find Orbit One 128GB in blue", "Saffron", 1500000, "B1", 1479900),
    ("Compare offers for the black Sona Beat 2 headphones", "Lotus", 180000, "M3", 179910),
    ("Find Nira Travel 500ml Green", None, 69000, None, None),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--reasoning-effort")
    parser.add_argument("--endpoint", default="http://localhost:11434/v1/chat/completions")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    catalog = load_catalog()
    rows = []
    for i, (query, card, budget, expected_id, expected_total) in enumerate(TASKS):
        for discover in ((True, False) if i % 2 == 0 else (False, True)):
            start = perf_counter()
            answer = shop(query, catalog, card, budget, "builtin", args.model, args.endpoint, discover, args.reasoning_effort)
            elapsed = perf_counter() - start
            correct = ("listing_id" in answer and answer["listing_id"] == expected_id
                       and answer["total_paise"] == expected_total)
            rows.append(dict(query=query, mode="discovery" if discover else "inline",
                             latency_s=elapsed, correct=correct, result=answer))
    summary = {}
    for mode in ("discovery", "inline"):
        selected = [r for r in rows if r["mode"] == mode]
        summary[mode] = {"median_s":median(r["latency_s"] for r in selected),
                         "passed":sum(r["correct"] for r in selected), "tasks":len(selected)}
    result = dict(model=args.model, reasoning_effort=args.reasoning_effort, summary=summary, results=rows)
    if args.out:
        args.out.write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
