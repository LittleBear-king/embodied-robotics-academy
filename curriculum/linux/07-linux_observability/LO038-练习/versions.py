"""Pure, fictional schema-compatibility and loss bookkeeping."""
import argparse
import json
from collections import Counter
from itertools import product

CARDS = (
    ("A", ("env1", "S1", "wait", 5), False),
    ("B", ("env1", "S2", "wait", 5000), False),
    ("C", ("env1", "S3", "wait", 5), False),
    ("D", ("env1", "S2", "wait", None), False),
    ("E", None, True),
    ("F", None, False),
    ("G", ("env1", "S2", "run", 5), False),
    ("H", ("env1", "S2", "wait", 0), False),
)
SCALES = {"old": {"S1": 1000}, "new": {"S1": 1000, "S2": 1}}
STATES = ("usable", "unsupported", "malformed", "not_comparable",
          "confirmed_loss", "pending", "evidence_conflict")


def classify(card, manual_loss, reader):
    if card is None:
        return ("confirmed_loss" if manual_loss else "pending"), None
    if manual_loss:
        return "evidence_conflict", None
    envelope, schema, kind, value = card
    if envelope != "env1" or schema not in SCALES[reader]:
        return "unsupported", None
    if type(value) is not int or value < 0:
        return "malformed", None
    if kind != "wait":
        return "not_comparable", None
    return "usable", value * SCALES[reader][schema]


def ledger(cards, reader):
    by_id = {tag: classify(card, loss, reader) for tag, card, loss in cards}
    if len(by_id) != len(cards):
        raise ValueError("duplicate ticket; reconcile before accounting")
    counts = Counter(state for state, _ in by_id.values())
    return {"by_id": by_id, "counts": {state: counts[state] for state in STATES},
            "opportunities": len(cards)}


def expected_grid():
    # Independent truth table: pick the allowed semantic branches as sets
    # instead of using the classifying function's priority flow.
    known = {"old": {("env1", "S1")}, "new": {("env1", "S1"), ("env1", "S2")}}
    for reader, env, schema, kind, value in product(
            ("old", "new"), ("env1", "env2"), ("S1", "S2", "S3"),
            ("wait", "run"), (None, -1, 0, 5, True)):
        columns = {"usable": False, "unsupported": False,
                   "malformed": False, "not_comparable": False}
        signature = (env, schema)
        good_value = value is not None and value is not True and value >= 0
        columns["unsupported"] = signature not in known[reader]
        columns["malformed"] = signature in known[reader] and not good_value
        columns["not_comparable"] = signature in known[reader] and good_value and kind == "run"
        columns["usable"] = signature in known[reader] and good_value and kind == "wait"
        picked, = (key for key, flag in columns.items() if flag)
        expected = value * (1000 if schema == "S1" else 1) if columns["usable"] else None
        yield ((env, schema, kind, value), reader, (picked, expected))


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def report():
    old, new = (ledger(CARDS, reader) for reader in ("old", "new"))
    expected = {
        "A": ("usable", 5000), "B": ("usable", 5000),
        "C": ("unsupported", None), "D": ("malformed", None),
        "E": ("confirmed_loss", None), "F": ("pending", None),
        "G": ("not_comparable", None), "H": ("usable", 0),
    }
    require(new["by_id"] == expected, "golden ticket mismatch")
    require(list(old["counts"].values()) == [1, 5, 0, 0, 1, 1, 0], "old totals")
    require(list(new["counts"].values()) == [3, 1, 1, 1, 1, 1, 0], "new totals")
    require(old["opportunities"] == new["opportunities"] == 8, "scope")
    require(ledger(tuple(reversed(CARDS)), "new") == new, "order dependence")
    require(classify(("env1", "S2", "wait", 5), True, "new") ==
            ("evidence_conflict", None), "conflict was collapsed")
    try:
        ledger(CARDS + (CARDS[0],), "new")
    except ValueError:
        pass
    else:
        raise SystemExit("duplicate ticket accepted")
    lattice = 0
    for card, reader, truth in expected_grid():
        require(classify(card, False, reader) == truth, "grid mismatch")
        lattice += 1
    require(lattice == 120, "wrong grid population")
    return {"lattice": lattice, "checks": 7, "old": old, "new": new}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    args = parser.parse_args()
    if not args.report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
