import argparse
from fractions import Fraction
import json
from pathlib import Path

LENGTHS = (2, 2, 2)
T = sum(LENGTHS)
ENERGY_MAX = 30
PEAK_MAX = 7
PLAN = 12
# Window means at a declared meter boundary, raw responses, unique acceptable responses.
CASES = {
    "A": ((4, 5, 6), 10, 8, True),
    "B": ((7, 5, 3), 11, 9, True),
    "C": ((8, 5, 2), 12, 10, True),
    "D": ((6, 5, 5), 12, 11, True),
    "E": ((3, 4, 4), 11, 8, True),
    "F": ((4, None, 5), 12, 11, True),
    "G": ((4, 5, 6), 12, 12, False),
}


def measure(powers, raw, good, boundary):
    value = {"raw": raw, "qualified": good, "qualified_rate": str(Fraction(good, T)),
             "energy": None, "avg_power": None, "peak_segment_power": None,
             "energy_per_qualified": None}
    if not 0 <= good <= min(raw, PLAN):
        raise ValueError("inconsistent useful count")
    if not boundary:
        return dict(value, status="different_boundary")
    if any(p is None for p in powers):
        return dict(value, status="missing_segment")
    energy = sum(p*d for p, d in zip(powers, LENGTHS))
    peak = max(powers)
    status = "eligible" if energy <= ENERGY_MAX and peak <= PEAK_MAX else (
        "over_energy" if energy > ENERGY_MAX else "over_segment_peak")
    return dict(value, status=status, energy=energy, avg_power=str(Fraction(energy,T)),
                peak_segment_power=peak, energy_per_qualified=str(Fraction(energy,good)) if good else None)


def report():
    table = {key: measure(*row) for key, row in CASES.items()}
    eligible = [key for key, row in table.items() if row["status"] == "eligible"]
    exact_budget = [key for key in eligible if table[key]["energy"] == ENERGY_MAX]
    return {"window": T, "planned": PLAN, "limits": [ENERGY_MAX, PEAK_MAX], "cases": table,
            "eligible": eligible, "exact_budget_eligible": exact_budget,
            "best_throughput": max(eligible, key=lambda key: table[key]["qualified"]),
            "best_energy_per_result": min(eligible, key=lambda key: Fraction(table[key]["energy_per_qualified"]))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--new-dir", type=Path, required=True)
    args = parser.parse_args()
    value = report()
    args.new_dir.mkdir()
    (args.new_dir / "report.json").write_text(json.dumps(value, sort_keys=True, indent=2)+"\n",
                                               encoding="utf-8")


if __name__ == "__main__":
    main()
