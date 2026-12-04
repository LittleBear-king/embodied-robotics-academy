import argparse
from fractions import Fraction
from itertools import product
import json
from pathlib import Path


def overlap(intervals, start, end):
    if not intervals or start >= end:
        raise ValueError("empty interval")
    if any(a >= b for a, b in intervals):
        raise ValueError("empty prediction member")
    if any(b > c for (_, b), (c, _) in zip(intervals, intervals[1:])):
        raise ValueError("prediction members overlap or are unsorted")
    shared = sum(max(0, min(b, end) - max(a, start)) for a, b in intervals)
    length = sum(b - a for a, b in intervals)
    return Fraction(shared, length + end - start - shared)


def report():
    plans = {
        "core": ((2, 6),),
        "split": ((2, 4), (5, 6)),
        "adjacent": ((7, 9),),
        "hull": ((1, 7),),
    }
    scenarios = list(product((1, 2), (6, 7)))
    threshold = Fraction(2, 3)
    result = {}
    for label, intervals in plans.items():
        values = [overlap(intervals, a, b) for a, b in scenarios]
        count = sum(value >= threshold for value in values)
        status = "all" if count == len(scenarios) else "none" if count == 0 else "mixed"
        result[label] = {"scores": list(map(str, values)), "range": list(map(str, (min(values), max(values)))),
                         "meets": count, "status": status}
    return {"reference": [list(pair) for pair in scenarios], "threshold": str(threshold),
            "scene_results": result, "unsupported": {"no_end_witness": None, "clock_disagreement": None}}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", required=True, type=Path)
    args = cli.parse_args()
    payload = report()
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
