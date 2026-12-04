"""Frozen fictional admission and evidence receipts; no system interaction."""
import argparse
import json
from collections import Counter
from itertools import product

# ticket, enrollment tick, independent evidence points in each lane
CARDS = (
    ("A", 0, ((2, "drained"), (3, "written"), (4, "durable"))),
    ("B", 1, ((6, "drained"), (7, "written"), (8, "durable"))),
    ("C", 2, ((9, "drained"), (9, "written"), (10, "durable"))),
    ("D", 3, ((6, "confirmed-drop"),)),
    ("E", 3, ((6, "drained"), (7, "write-failure"))),
    ("F", 4, ((6, "drained"), (7, "written"))),
    ("G", 5, ()),
)
VALID = {
    (): "pending-drain",
    ("drained",): "pending-write",
    ("drained", "written"): "pending-durability",
    ("drained", "written", "durable"): "durable",
    ("confirmed-drop",): "confirmed-drop",
    ("drained", "write-failure"): "write-failure",
}


def verdict(ticket, seal, cutoff):
    _, admitted_at, points = ticket
    points = tuple((tick, stage) for tick, stage in points if tick <= cutoff)
    if admitted_at >= seal:
        return "out-of-scope" if not points else "evidence-conflict"
    if any(t < admitted_at for t, _ in points) or any(
            a[0] > b[0] for a, b in zip(points, points[1:])):
        return "evidence-conflict"
    prefix = tuple(stage for _, stage in points)
    return VALID.get(prefix, "evidence-conflict")


def ledger(cards, seal, cutoff):
    if cutoff < seal or len({r[0] for r in cards}) != len(cards):
        raise ValueError("invalid scope or duplicate identity")
    states = {r[0]: verdict(r, seal, cutoff) for r in cards}
    return {"states": states, "counts": dict(Counter(states.values())),
            "qualified": sum(r[1] < seal for r in cards)}


def require(ok, label):
    if not ok:
        raise SystemExit(label)


def report():
    first = ledger(CARDS, 5, 8)
    later = ledger(CARDS, 5, 10)
    expected = {"A":"durable","B":"durable","C":"pending-drain","D":"confirmed-drop",
                "E":"write-failure","F":"pending-durability","G":"out-of-scope"}
    require(first["states"] == expected and first["qualified"] == 6, "initial snapshot")
    expected["C"] = "durable"
    require(later["states"] == expected and later["qualified"] == 6, "late evidence")
    require(ledger(tuple(reversed(CARDS)), 5, 8) == first, "card order")
    require(verdict(("x", 2, ((3,"durable"),)), 5, 8) == "evidence-conflict",
            "durability without predecessors")
    require(verdict(("x", 5, ((6,"drained"),)), 5, 8) == "evidence-conflict",
            "unauthorized late enrollment evidence")
    try:
        ledger(CARDS + (CARDS[0],), 5, 8)
    except ValueError:
        pass
    else:
        raise SystemExit("duplicate identity")
    # Independent prefix oracle: each list intentionally valid, cut it by count.
    oracle = (
        (("drained","written","durable"),
         ("pending-drain","pending-write","pending-durability","durable")),
        (("confirmed-drop",), ("pending-drain","confirmed-drop")),
        (("drained","write-failure"), ("pending-drain","pending-write","write-failure")),
    )
    grid = 0
    for (stages, expected_prefixes), start, cut in product(oracle, range(5), range(5, 11)):
        events = tuple((start+1+index*2, stage) for index, stage in enumerate(stages))
        visible = min(len(stages), max(0, (cut-start+1)//2))
        require(verdict(("id",start,events),5,cut)==expected_prefixes[visible], "grid")
        grid += 1
    require(grid == 90, "grid size")
    wall = {"base_request":100,"base_release":104,"tracked_request":106,
            "tracked_ack":108,"tracked_freeze":109,"tracked_drain":116,
            "tracked_finalize":121,"tracked_release":123}
    require(wall["tracked_release"]-wall["base_release"] == 19, "equal wall boundary")
    return {"first": first, "later": later, "grid": grid,"groups": 8,"wall": wall}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
