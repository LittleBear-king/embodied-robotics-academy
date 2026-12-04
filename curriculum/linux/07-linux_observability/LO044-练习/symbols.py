"""Only symbolic flashcards. No actual address, process, parser or system input."""
import argparse
import json
from collections import Counter
from itertools import product

CATALOG = {
    ("U", "image-a", "space-u", "A1"): {"square": "u:stage-a"},
    ("U", "image-a", "space-u", "A2"): {"square": "u:stage-b"},
    ("K", "image-k", "space-k", "K1"): {"square": "k:stage-a"},
}
CARDS = (
    ("A", 3, ("U", "image-a", "space-u", "A1", "square")),
    ("B", 2, ("K", "image-k", "space-k", "K1", "square")),
    ("C", 1, ("U", "image-a", "space-u", "A2", "square")),
    ("D", 1, ("K", "image-k", "space-k", "K0", "square")),
    ("E", 1, ("U", "image-a", None, "A1", "square")),
    ("F", 2, ("U", "image-a", "space-u", "A1", "circle")),
    ("G", 1, ("U", "image-a", "space-k", "A1", "square")),
    ("H", 1, ("U", "image-a", "space-u", "A1", "square")),
)


def resolve(card):
    if any(field is None for field in card):
        return "unknown-context", None
    domain, image, space, build, position = card
    matches = [key for key in CATALOG if key[:3] == (domain, image, space)]
    if not matches:
        return "context-mismatch", None
    dictionary = CATALOG.get((domain, image, space, build))
    if dictionary is None:
        return "build-mismatch", None
    if position not in dictionary:
        return "unknown-position", None
    return "resolved", dictionary[position]


def ledger(cards):
    if len({item[0] for item in cards}) != len(cards):
        raise ValueError("duplicate ticket")
    signs, weights, identities = {}, Counter(), Counter()
    for tag, weight, token in cards:
        if weight <= 0:
            raise ValueError("invalid weight")
        state, label = resolve(token)
        signs[tag] = (state, label)
        weights[state] += weight
        if label is not None:
            identities[label] += weight
    return {"signs": signs, "weights": dict(weights), "symbols": dict(identities),
            "total_weight": sum(weights.values())}


def require(test, label):
    if not test:
        raise SystemExit(label)


def report():
    r = ledger(CARDS)
    require(r["weights"] == {"resolved": 7, "build-mismatch": 1, "unknown-context": 1,
                              "unknown-position": 2, "context-mismatch": 1}, "mass")
    require(r["symbols"] == {"u:stage-a": 4, "u:stage-b": 1, "k:stage-a": 2}, "symbol IDs")
    require(r["total_weight"] == 12 and r["signs"]["D"] == ("build-mismatch", None),
            "scope and stale build")
    require(ledger(tuple(reversed(CARDS))) == r, "order dependence")
    try:
        ledger(CARDS + (CARDS[0],))
    except ValueError:
        pass
    else:
        raise SystemExit("duplicate ticket admitted")
    # An independent list of the only resolvable complete tokens.
    accepted = {
        ("U", "image-a", "space-u", "A1", "square"): "u:stage-a",
        ("U", "image-a", "space-u", "A2", "square"): "u:stage-b",
        ("K", "image-k", "space-k", "K1", "square"): "k:stage-a",
    }
    grid = 0
    for row in product(("U", "K", None), ("image-a", "image-k"),
                       ("space-u", "space-k", None), ("A1", "A2", "K1", "K0"),
                       ("square", "circle")):
        state, label = resolve(row)
        oracle = accepted.get(row)
        require(label == oracle and (state == "resolved") == (oracle is not None), "grid")
        grid += 1
    require(grid == 144, "grid size")
    wall = {"baseline_task": 100, "retained_task": 103, "cold_offline": 20, "warm_offline": 7}
    wall["cold_serial_total"] = wall["retained_task"] + wall["cold_offline"]
    wall["warm_serial_total"] = wall["retained_task"] + wall["warm_offline"]
    require((wall["cold_serial_total"], wall["warm_serial_total"]) == (123, 110),
            "independent budget")
    r.update({"grid": grid, "groups": 7, "external_wall": wall})
    return r


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
