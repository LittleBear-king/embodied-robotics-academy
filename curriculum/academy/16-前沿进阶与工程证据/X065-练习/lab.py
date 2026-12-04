import argparse
from fractions import Fraction
import json
from pathlib import Path

WINDOW = 18
LIMIT = 4
# planned, capture, ingress, start, finish, matched sink rows (tick, comparable clock)
PAPER = {
    "A": (0, 0, "accepted", 2, 3, [(4, True)]),
    "B": (2, None, "none", None, None, []),
    "C": (4, 4, "explicit_drop", None, None, []),
    "D": (6, 6, "accepted", 8, 11, [(12, True)]),
    "E": (8, 8, "accepted", 9, 10, []),
    "F": (10, 10, "accepted", 10, 11, [(11, True), (13, True)]),
    "G": (12, 12, "accepted", 13, 14, [(13, False)]),
    "H": (14, 14, "accepted", 14, None, []),
}


def grade(planned, capture, ingress, start, finish, sink):
    if capture is None:
        return {"state": "no_capture", "age": None, "budget": "miss"}
    if ingress == "explicit_drop":
        return {"state": "ingress_drop", "age": None, "budget": "miss"}
    if finish is None or not sink:
        state = "still_inflight" if finish is None else "no_sink_witness"
        return {"state": state, "age": None, "budget": "miss" if WINDOW-capture >= LIMIT else "unknown"}
    comparable = [tick for tick, valid in sink if valid]
    if not comparable:
        return {"state": "incomparable_clock", "age": None, "budget": "unknown"}
    age = min(comparable) - capture
    return {"state": "delivered", "age": age, "budget": "pass" if age <= LIMIT else "miss"}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", required=True, type=Path)
    args = cli.parse_args()
    states = {k: grade(*raw) for k, raw in PAPER.items()}
    order = [name for _, name in sorted((min(t for t, valid in row[-1] if valid), name)
                                         for name, row in PAPER.items() if any(v for _, v in row[-1]))]
    counters = {"planned": len(PAPER), "captured": sum(row[1] is not None for row in PAPER.values()),
                "accepted": sum(row[2] == "accepted" for row in PAPER.values()),
                "inference_finished": sum(row[4] is not None for row in PAPER.values()),
                "raw_sink_rows": sum(len(row[-1]) for row in PAPER.values()),
                "distinct_sink_ids": sum(bool(row[-1]) for row in PAPER.values()),
                "timed_sink_ids": len(order)}
    yes = sum(row["budget"] == "pass" for row in states.values())
    unknown = sum(row["budget"] == "unknown" for row in states.values())
    report = {"window": WINDOW, "deadline": LIMIT, "cases": states, "counts": counters,
              "sink_comparable_order": order,
              "planned_budget_bounds": [str(Fraction(k, len(PAPER))) for k in (yes, yes+unknown)]}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
