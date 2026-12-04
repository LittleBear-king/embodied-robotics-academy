"""Static fictional retention cards; no external inputs or machine data."""
import argparse
import json
from collections import Counter
from fractions import Fraction
from itertools import product

CARDS = (
    ("a1", "A", 4, "X"), ("a2", "A", 4, "Y"),
    ("a3", "A", 2, "unknown"), ("a4", "A", 2, "missing"),
    ("b1", "B", 3, "X"), ("b2", "B", 1, "Y"),
    ("b3", "B", 4, "unknown"), ("b4", "B", 2, "unknown"),
    ("b5", "B", 2, "missing"),
)


def summarize(cards, patches=()):
    originals = {row[0]: row for row in cards}
    answers = dict(patches)
    if len(originals) != len(cards) or len(answers) != len(patches):
        raise ValueError("duplicate evidence ID")
    for ticket, value in answers.items():
        if ticket not in originals or originals[ticket][3] != "unknown" or value not in {"X", "Y"}:
            raise ValueError("patch lacks an unresolved matching original")
    groups = {}
    for ticket, cohort, weight, state in cards:
        if weight <= 0 or state not in {"X", "Y", "unknown", "missing"}:
            raise ValueError("invalid card")
        groups.setdefault(cohort, Counter())[answers.get(ticket, state)] += weight
    out = {}
    for cohort, x in groups.items():
        known = x["X"] + x["Y"]
        received = known + x["unknown"]
        out[cohort] = {"plan": received + x["missing"], "received": received,
                       "known": known, "unknown": x["unknown"], "missing": x["missing"],
                       "X": x["X"], "Y": x["Y"],
                       "within_known": str(Fraction(x["X"], known)) if known else None,
                       "known_X_over_received": str(Fraction(x["X"], received)) if received else None,
                       "received_X_bounds": [x["X"], x["X"] + x["unknown"]]}
    return out


def require(test, label):
    if not test:
        raise SystemExit(label)


def report():
    frozen = summarize(CARDS)
    revised = summarize(CARDS, (("b3", "Y"),))
    require([frozen[k]["within_known"] for k in ("A", "B")] == ["1/2", "3/4"],
            "conditional ranking")
    require([frozen[k]["known_X_over_received"] for k in ("A", "B")] == ["2/5", "3/10"],
            "baseline denominator")
    require([frozen[k]["received_X_bounds"] for k in ("A", "B")] == [[4, 6], [3, 9]],
            "bounds")
    require(revised["B"] == {"plan": 12, "received": 10, "known": 8, "unknown": 2,
                            "missing": 2, "X": 3, "Y": 5, "within_known": "3/8",
                            "known_X_over_received": "3/10", "received_X_bounds": [3, 5]},
            "late proof")
    require(summarize(CARDS) == frozen and summarize(tuple(reversed(CARDS))) == frozen,
            "immutable baseline")
    for bad in ((("b5", "Y"),), (("b1", "Y"),), (("b3", "Y"), ("b3", "X")), (("other", "X"),)):
        try:
            summarize(CARDS, bad)
        except ValueError:
            continue
        raise SystemExit("invalid patch accepted")
    grid = 0
    for x, y, uncertain in product(range(4), repeat=3):
        card = tuple((f"{tag}{i}", "A", 1, tag)
                     for tag, n in (("X", x), ("Y", y), ("unknown", uncertain))
                     for i in range(n))
        if not card:
            continue
        actual = summarize(card)["A"]["received_X_bounds"]
        possible = {x + answers.count("X") for answers in product(("X", "Y"), repeat=uncertain)}
        require(actual == [min(possible), max(possible)], "enumerated bounds")
        grid += 1
    require(grid == 63, "grid population")
    rows = Counter(state for _, _, _, state in CARDS)
    cost = {"base_task": 100, "aggregate_task": 104, "retain_task": 109,
            "known_row_units": (rows["X"] + rows["Y"]) * 4,
            "unknown_row_units": rows["unknown"] * 6}
    cost["all_retained_storage_units"] = cost["known_row_units"] + cost["unknown_row_units"]
    require(cost["all_retained_storage_units"] == 34, "storage")
    return {"frozen": frozen, "revised": revised, "grid": grid, "groups": 8, "external_cost": cost}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
