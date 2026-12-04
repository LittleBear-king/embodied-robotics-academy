import argparse
from fractions import Fraction
import json
from pathlib import Path

BUDGET = 10
# Each tuple is first scheduled, second scheduled, third scheduled.
# ("observed", number), ("censored", audited cutoff age), ("missing", None).
PLAN = {
    "A": (("observed", 12), ("observed", 4), ("observed", 5)),
    "B": (("censored", 20), ("observed", 5), ("observed", 4)),
    "C": (("missing", None), ("observed", 6), ("missing", None)),
    "D": (("observed", 8), ("observed", 7), ("observed", 9)),
    "E": (("observed", 20), ("observed", 8), ("observed", 5)),
}


def classify(kind, value):
    if kind == "observed":
        return "pass" if value <= BUDGET else "miss"
    if kind == "censored":
        return "miss" if value >= BUDGET else "unknown"
    if kind == "missing" and value is None:
        return "unknown"
    raise ValueError("invalid phase evidence")


def overview(rows):
    exact = sorted(value for kind, value in rows if kind == "observed")
    outcome = [classify(*r) for r in rows]
    yes, maybe = outcome.count("pass"), outcome.count("unknown")
    return {"plan": len(rows), "exact": exact, "mean_exact": str(Fraction(sum(exact), len(exact))),
            "budget_bounds": [str(Fraction(n, len(rows))) for n in (yes, yes + maybe)],
            "counts": {k: outcome.count(k) for k in ("pass", "miss", "unknown")}}


def report():
    first = [rows[0] for rows in PLAN.values()]
    later = [r for rows in PLAN.values() for r in rows[1:]]
    comparables = {label: rows[1][1] - rows[0][1] for label, rows in PLAN.items()
                   if rows[0][0] == rows[1][0] == "observed"}
    first_available = {label: next((i for i, row in enumerate(rows, 1) if row[0] == "observed"), None)
                       for label, rows in PLAN.items()}
    return {"budget": BUDGET, "first_scheduled": overview(first), "later_scheduled": overview(later),
            "all_scheduled": overview(first + later), "paired_first_second": comparables,
            "paired_mean": str(Fraction(sum(comparables.values()), len(comparables))),
            "first_available_index": first_available, "records": PLAN}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    args = cli.parse_args()
    value = report()
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(value, sort_keys=True, indent=2) + "\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
