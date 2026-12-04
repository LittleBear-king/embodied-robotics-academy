import argparse
import json
from pathlib import Path

END = 8
LIMIT = 9
SAMPLE = (0, 2, 4, 6)
# start, end (excluded), unique bytes in artificial units, owner multiplicity.
PAPER = {
    "short_shared": (None, [(0,8,4,1), (3,4,7,1), (2,6,3,2)]),
    "same_tick_replace": (None, [(0,4,5,1), (4,8,5,1)]),
    "outside_end": (None, [(1,7,4,1), (8,9,30,1)]),
    "carries": (None, [(-2,3,4,1), (2,10,3,1)]),
    "reset_scope_unknown": ("reset_scope_unknown", None),
    "missing_middle": ("missing_middle", None),
}


def measure(reason, objects):
    if reason:
        return {"reason": reason, "unique_by_cell": None, "owner_sum_by_cell": None,
                "unique_peak": None, "sampled_peak": None, "owner_sum_peak": None,
                "unique_area": None, "peak_cells": None, "budget": "unknown"}
    unique, owner_sum = [], []
    for cell in range(END):
        both = [(units, owners) for lo, hi, units, owners in objects if lo <= cell < hi]
        unique.append(sum(units for units, _ in both))
        owner_sum.append(sum(units * owners for units, owners in both))
    maximum = max(unique)
    return {"reason": None, "unique_by_cell": unique, "owner_sum_by_cell": owner_sum,
            "unique_peak": maximum, "sampled_peak": max(unique[i] for i in SAMPLE),
            "owner_sum_peak": max(owner_sum), "unique_area": sum(unique),
            "peak_cells": [i for i, size in enumerate(unique) if size == maximum],
            "budget": "pass" if maximum <= LIMIT else "miss"}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    args = cli.parse_args()
    report = {"window":[0,END], "samples":list(SAMPLE), "limit":LIMIT,
              "cases": {key: measure(*row) for key, row in PAPER.items()}}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
