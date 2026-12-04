import argparse
from fractions import Fraction
import json
from pathlib import Path

GOAL = 9
LIMIT = Fraction(5, 2)
# Per equal-duration slot: capacity rates and credited-work rates.
# Missing segment has a stated JOINT completion: (2,2) or (6,6), not independent.
FILES = {
    "stable": [((4,4,4,4), (4,4,4,4))],
    "slow_first": [((2,2,6,6), (2,2,6,6))],
    "fast_first": [((6,6,2,2), (6,6,2,2))],
    "same_capacity_less_work": [((6,6,2,2), (1,1,2,2))],
    "bounded_gap": [((4,2,4,4), (4,2,4,4)), ((4,6,4,4), (4,6,4,4))],
    "exact_deadline": [((2,4,6,4), (2,4,6,4))],
    "wrong_reference": None,
}


def finish(work):
    acc = 0
    for idx, rate in enumerate(work):
        if rate and acc + rate >= GOAL:
            return idx + Fraction(GOAL - acc, rate)
        acc += rate
    return None


def at_limit(work):
    return sum(rate * max(Fraction(0), min(Fraction(1), LIMIT - k)) for k, rate in enumerate(work))


def account(cases):
    if cases is None:
        return {"status": "uncomparable", "observations": None, "budget": None}
    reports, status = [], set()
    for rates, work in cases:
        elapsed = finish(work)
        reports.append({"capacity_total": sum(rates), "avg_capacity": str(Fraction(sum(rates), len(rates))),
                        "work_by_deadline": str(at_limit(work)), "finish": str(elapsed) if elapsed is not None else None})
        status.add("pass" if elapsed is not None and elapsed <= LIMIT else "miss")
    return {"status": "alternatives" if len(cases) > 1 else "comparable",
            "observations": reports, "budget": sorted(status)}


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--new-dir", type=Path, required=True)
    args = cli.parse_args()
    value = {"goal": GOAL, "deadline": str(LIMIT), "window": 4,
             "cases": {name: account(data) for name, data in FILES.items()}}
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(value, sort_keys=True, indent=2)+"\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
