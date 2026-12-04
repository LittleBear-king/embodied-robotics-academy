"""Synthetic phase, delay-evidence, and independent cost cards only."""
import argparse
import json
from fractions import Fraction
from itertools import product

N = 24
HOT = (3, 7, 11, 15, 19, 23)
DESIGNS = (
    ("A", 6, 1, 102),
    ("B", 4, 0, 103),
    ("C", 3, 2, 105),
    ("D", 2, 1, 108),
    ("E", 1, 0, 116),
)


def selected(n, period, phase):
    if n < 0 or period < 1 or not 0 <= phase < period:
        raise ValueError("invalid schedule")
    return tuple(i for i in range(n) if i % period == phase)


def row(n, hot, period, phase):
    found = selected(n, period, phase)
    count = len(set(hot) & set(found))
    return {"selected": len(found), "hot_selected": count,
            "hot_fraction": str(Fraction(count, len(found))) if found else None}


def require(test, label):
    if not test:
        raise SystemExit(label)


def report():
    series = {name: {**row(N, HOT, p, phi), "external_wall": t, "increment": t-100}
              for name, p, phi, t in DESIGNS}
    require([(v["selected"], v["hot_selected"]) for v in series.values()] ==
            [(4, 2), (6, 0), (8, 2), (12, 6), (24, 6)], "rate phase grid")
    require([v["increment"] for v in series.values()] == [2, 3, 5, 8, 16], "wall")
    require([row(N, HOT, 4, phase)["hot_selected"] for phase in range(4)]
            == [0, 0, 0, 6], "period-4 phase sweep")
    require([row(N, HOT, 3, phase)["hot_selected"] for phase in range(3)]
            == [2, 2, 2], "period-3 phase sweep")
    committed = set(selected(N, 2, 1))
    lost, pending = {17, 19}, {21, 23}
    received = set(range(1, 16, 2))
    require(received | lost | pending == committed and
            sum(map(len, (received, lost, pending))) == len(committed), "handoff")
    statuses = {"unselected": N-len(committed), "received": len(received),
                "lost": len(lost), "pending": len(pending),
                "hot_received": len(set(HOT) & received),
                "hot_lost": len(set(HOT) & lost), "hot_pending": len(set(HOT) & pending)}
    require(statuses == {"unselected": 12, "received": 8, "lost": 2, "pending": 2,
                         "hot_received": 4, "hot_lost": 1, "hot_pending": 1}, "statuses")
    try:
        selected(N, 4, 4)
    except ValueError:
        pass
    else:
        raise SystemExit("invalid phase was accepted")
    grid = 0
    for n, p in product(range(25), range(1, 9)):
        for phi in range(p):
            expected = list(range(phi, n, p))
            actual = row(n, (i for i in HOT if i < n), p, phi)
            require(actual["selected"] == len(expected) and
                    actual["hot_selected"] == sum(i in HOT for i in expected), "grid")
            grid += 1
    require(grid == 900, "grid size")
    return {"window": N, "full_hot": len(HOT), "baseline_wall": 100, "designs": series,
            "D_status": statuses, "grid": grid, "groups": 8}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
