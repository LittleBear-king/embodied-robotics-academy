import argparse
import itertools
import json
from pathlib import Path


def check(condition, description):
    if not condition:
        raise SystemExit(description)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("report", type=Path)
    r = json.loads(p.parse_args().report.read_text())
    expected = {
        "endpoint_only": [None,[7,9]],
        "hidden_crossing": ["INTERSECTION",[7,17]],
        "lower_branch": ["CLEAR",[-1,9]],
        "paper_touch": ["TOUCH",[7,12]],
        "finite_width": ["INTERSECTION",[5,13]],
        "wide_bend": [True,"10"],
        "tight_bend": [False,"13/2"],
        "points_not_profile": [None,None],
        "missing_limit": [None,None],
        "service_ok": True, "service_neck": False, "service_no_visibility": None,
        "service_no_connector_path": None,
    }
    check(r["cases"] == expected, "reference cards differ")
    check(r["evidence"] == "SYNTHETIC_ONLY" and r["hardware"] == "NOT_RUN"
          and r["actual_harness"] == r["actual_maintenance"] == "NOT_CHECKED",
          "evidence labels differ")
    # Enumerate integer levels in span (continuous by intermediate value);
    # every extreme and obstacle edge is integral in this grid.
    expected_grid = {}
    for b, h, w in itertools.product(range(3,10),range(-3,4),range(4)):
        occupied = {b+t+s for t in range(min(0,h),max(0,h)+1) for s in range(-w,w+1)}
        overlap = occupied.intersection(range(8,12))
        kind = "CLEAR" if not overlap else "TOUCH" if (
            max(occupied) == 8 or min(occupied) == 11
        ) else "INTERSECTION"
        expected_grid[b,h,w] = [kind,[min(occupied),max(occupied)]]
    check(len(r["grid"]) == len(expected_grid) == 196, "row count differs")
    rows = {(b,h,w): [kind,bounds] for b,h,w,kind,bounds in r["grid"]}
    check(rows == expected_grid, "sweep grid differs")
    print("ARM018: 13 paper cards, 196 sweep cells, synthetic only")


if __name__ == "__main__":
    main()
