"""Synthetic block times and deterministic paper selection; no live observation."""
import argparse
import json
from collections import Counter
from itertools import product

BLOCKS = (
    ("warm-1", "AB", 100, 112),
    ("warm-2", "BA", 110, 104),
    ("burst-1", "AB", 200, 216),
    ("burst-2", "BA", 210, 208),
)
OPPORTUNITIES = tuple(range(16))
RARE = frozenset((3, 7, 11, 15))


def offsets(blocks):
    if len({row[0] for row in blocks}) != len(blocks):
        raise ValueError("duplicate block")
    out = {}
    for block, order, a, b in blocks:
        if order not in ("AB", "BA") or min(a, b) <= 0:
            raise ValueError("bad evidence")
        out[block] = (order, b - a)
    return out


def selected(period, phase, tickets):
    if period <= 0 or not 0 <= phase < period:
        raise ValueError("invalid phase")
    return tuple(ticket for ticket in tickets if ticket % period == phase)


def evidence(phase=0):
    chosen = selected(4, phase, OPPORTUNITIES)
    known_loss, pending = {8}, {12}
    statuses = {}
    for i in OPPORTUNITIES:
        if i not in chosen:
            status = "not-selected"
        elif i in known_loss:
            status = "confirmed-loss"
        elif i in pending:
            status = "pending"
        else:
            status = "saved"
        statuses[i] = status
    return dict(Counter(statuses.values()))


def require(test, label):
    if not test:
        raise SystemExit(label)


def report():
    diffs = offsets(BLOCKS)
    orders = {order: [delta for current, delta in diffs.values() if current == order]
              for order in ("AB", "BA")}
    require(diffs == {"warm-1": ("AB", 12), "warm-2": ("BA", -6),
                      "burst-1": ("AB", 16), "burst-2": ("BA", -2)}, "differences")
    require(sum(d for _, d in diffs.values()) == 20, "balanced mean")
    require(orders == {"AB": [12, 16], "BA": [-6, -2]}, "order stratification")
    try:
        offsets(BLOCKS + (BLOCKS[0],))
    except ValueError:
        pass
    else:
        raise SystemExit("duplicate block admitted")
    phase_rows = {
        p: (len(chosen), len(RARE.intersection(chosen)))
        for p in range(4)
        for chosen in (selected(4, p, OPPORTUNITIES),)
    }
    require(phase_rows == {0: (4, 0), 1: (4, 0), 2: (4, 0), 3: (4, 4)}, "rare coverage")
    require(evidence() == {"not-selected": 12, "saved": 2,
                           "confirmed-loss": 1, "pending": 1}, "evidence")
    lattice = 0
    for period, n in product(range(1, 7), range(0, 17)):
        for phase in range(period):
            found = selected(period, phase, range(n))
            truth = tuple(range(phase, n, period))
            require(found == truth, "arithmetic-progression oracle")
            lattice += 1
    require(lattice == 357, "grid size")
    return {"deltas": diffs, "sum_delta": 20, "number_of_pairs": 4,
            "order_deltas": orders, "opportunities": 16,
            "phases": phase_rows, "phase0_counts": evidence(),
            "grid_cases": lattice, "check_groups": 7}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", action="store_true")
    if not parser.parse_args().report:
        parser.error("--report is required")
    print(json.dumps(report(), sort_keys=True, separators=(",", ":")))
