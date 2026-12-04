import argparse
from itertools import product


def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def deadline(start, end, limit):
    if end[1] - start[0] <= limit:
        return "timely"
    if end[0] - start[1] > limit:
        return "late"
    return "unknown"


def contract(tx, peer):
    plan = {k: (0, 1) for k in "abcdefh"}
    unique = {}
    for row in tx:
        event = row[0]
        check(event not in unique or unique[event] == row, "conflicting fixture event")
        unique[event] = row
    transfers = {(k, try_id) for _, batch, k, try_id, status, quantity in unique.values()
                 if batch == 1 and k in plan and status == "complete" and quantity == 4}
    claims = {}
    for batch, k, attempt, kind, comparable, end in peer:
        ident = (k, attempt)
        if batch == 1 and ident in transfers and kind == "endpoint" and comparable:
            check(k not in claims, "multiple eligible fixture endpoints")
            claims[k] = deadline(plan[k], end, 5)
    counts = {k: list(claims.values()).count(k) for k in ("timely", "late")}
    return (8, len(plan), len({k for k, _ in transfers}), len(claims),
            counts["timely"], counts["late"], 8 - sum(counts.values()))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--report", action="store_true", required=True)
    p.parse_args()
    tx = [
        (1, 1, "a", 1, "complete", 4), (2, 1, "b", 1, "error", 2),
        (3, 1, "c", 1, "complete", 4), (4, 1, "d", 1, "complete", 4),
        (5, 1, "e", 1, "complete", 4), (6, 0, "f", 1, "complete", 4),
        (7, 1, "g", 1, "complete", 4), (8, 1, "h", 1, "error", 2),
        (9, 1, "h", 2, "complete", 4),
    ]
    tx += [tx[-1]]
    peer = [
        (1, "a", 1, "endpoint", True, (3, 4)),
        (1, "c", 1, "echo", True, (3, 4)),
        (1, "c", 1, "endpoint", False, (4, 5)),
        (1, "d", 1, "endpoint", True, (6, 8)),
        (1, "e", 1, "endpoint", True, (7, 8)),
        (1, "h", 2, "endpoint", True, (4, 5)),
    ]
    base = contract(tx, peer)
    check(base == (8, 7, 5, 4, 2, 1, 5), "base mismatch")
    check(contract(tx[::-1], peer[::-1]) == base, "order issue")
    check(contract(tx[:-1], peer) == base, "replica changed result")
    wrong_attempt = [*peer[:-1], (1, "h", 1, "endpoint", True, (4, 5))]
    check(contract(tx, wrong_attempt) == (8, 7, 5, 3, 1, 1, 6), "mixed attempts")
    short = [tx[0], (2, 1, "b", 1, "complete", 2), *tx[2:]]
    check(contract(short, peer) == base, "short completion promoted")
    full = [tx[0], (2, 1, "b", 1, "complete", 4), *tx[2:]]
    check(contract(full, peer) == (8, 7, 6, 4, 2, 1, 5), "missing layer separation")
    opts = [(lo, hi) for lo in range(4) for hi in range(lo, 4)]
    grid = 0
    for start, end, threshold in product(opts, opts, range(3)):
        outcomes = {te-ts <= threshold for ts in range(start[0], start[1]+1)
                    for te in range(end[0], end[1]+1)}
        independent = "unknown" if len(outcomes) != 1 else ("timely" if True in outcomes else "late")
        check(deadline(start, end, threshold) == independent, "interval truth mismatch")
        grid += 1
    check(grid == 300, "grid size mismatch")
    check(sum(base[-3:]) == base[0], "population conservation")
    keys = ("planned", "accepted", "transfer", "endpoint", "timely", "late", "unknown")
    summary = " ".join(f"{key}={value}" for key, value in zip(keys, base))
    print(f"contract=LO080-v1 {summary} replica=1 interval_checks={grid} alternatives=5")


if __name__ == "__main__":
    main()

