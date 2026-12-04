import argparse
from itertools import product


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def compare(a, b, ca, cb, limit):
    if a is None or b is None or ca != cb or b < a:
        return "unknown"
    return "timely" if b - a <= limit else "late"


def record(event, trial, item, attempt, kind, clock, clock_value, observed):
    return ((trial, event), (item, attempt, kind, clock, clock_value), observed)


def ledger(rows):
    events = {}
    for key, core, _ in rows:
        check(key not in events or events[key] == core, "conflicting replica")
        events[key] = core
    starts, ends = {}, {}
    for (trial, _), (item, attempt, kind, clock, stamp) in events.items():
        if trial != 1:
            continue
        key = (item, attempt)
        if kind in ("accept", "endpoint"):
            destination = starts if kind == "accept" else ends
            check(key not in destination, "duplicate logical endpoint")
            destination[key] = (clock, stamp)
    results = []
    for key in (("a", 1), ("b", 1), ("c", 1), ("d", 1), ("e", 1), ("f", 2)):
        ca, a = starts[key]
        cb, b = ends.get(key, ("", None))
        results.append(compare(a, b, ca, cb, 5))
    return len(events), results


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    rows = [
        record(1, 1, "a", 1, "accept", "x", 2, 30),
        record(2, 1, "b", 1, "accept", "x", 3, 35),
        record(3, 1, "c", 1, "accept", "x", 4, 31),
        record(4, 1, "d", 1, "accept", "x", 6, 40),
        record(5, 1, "e", 1, "accept", "x", 4, 36),
        record(6, 1, "f", 2, "accept", "x", 3, 37),
        record(7, 1, "a", 1, "endpoint", "x", 7, 25),
        record(7, 1, "a", 1, "endpoint", "x", 7, 27),
        record(8, 1, "b", 1, "endpoint", "x", 10, 40),
        record(9, 1, "c", 1, "endpoint", "x", None, 34),
        record(10, 1, "d", 1, "endpoint", "y", 11, 44),
        record(11, 0, "e", 1, "endpoint", "x", 8, 38),
        record(12, 1, "e", 1, "echo", "x", 6, 39),
        record(13, 1, "f", 1, "endpoint", "x", 4, 38),
    ]
    n, states = ledger(rows)
    check((n, states) == (13, ["timely", "late"] + ["unknown"] * 4), "ledger mismatch")
    check(ledger(rows[::-1]) == (n, states), "order affects result")
    try:
        ledger([*rows, record(7, 1, "a", 1, "endpoint", "x", 9, 26)])
    except RuntimeError as e:
        check(str(e) == "conflicting replica", "wrong conflict handling")
    else:
        raise RuntimeError("conflicting replica not detected")
    grid = 0
    values = (0, 1, 2, None)
    valid_pairs = {(s, s+d): d for s in range(3) for d in range(3-s)}
    for a, b, ca, cb, lim in product(values, values, "xy", "xy", range(3)):
        if ca != cb or (a, b) not in valid_pairs:
            truth = "unknown"
        else:
            truth = "timely" if valid_pairs[a, b] in range(lim+1) else "late"
        check(compare(a, b, ca, cb, lim) == truth, "grid discrepancy")
        grid += 1
    check(grid == 192, "grid count mismatch")
    matched = " ".join(f"{k}={states.count(k)}" for k in ("timely", "late", "unknown"))
    print(f"contract=LO081-v1 observations={len(rows)} events={n} replicas={len(rows)-n} planned={len(states)} {matched} grid={grid} conflict_checks=1")


if __name__ == "__main__":
    main()

