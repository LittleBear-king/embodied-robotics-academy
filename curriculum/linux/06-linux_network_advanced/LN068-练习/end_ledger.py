from itertools import product

START, STOP, CLOSE = 0, 5, 8
ROWS = (
    ("old", 0, 0, 0), ("old", 2, 2, 2), ("old", 4, 6, 3),
    ("old", 3, 8, 5), ("old", 5, 5, 8), ("new", 6, 6, 0),
)

def need(ok, details):
    if not ok:
        raise RuntimeError(details)

def verdict(row, asof):
    gen, birth, delivery, value = row
    if gen != "old":
        return "OTHER"
    if delivery < birth:
        return "INVALID-TIME"
    if delivery > asof:
        return "NOT-VISIBLE"
    if not START <= birth < STOP:
        return "OUTSIDE-SOURCE"
    if delivery >= CLOSE:
        return "AFTER-CUTOFF"
    return "ADOPT"

def state(tick, cert):
    if tick < START:
        return "NOT-STARTED"
    if tick < STOP:
        return "ACTIVE"
    if tick < CLOSE:
        return "DRAIN"
    return "TERMINATED" if cert is not None and CLOSE <= cert <= tick else "UNCLOSED"

def view(rows, tick, cert):
    usable = {r[1]: r[3] for r in rows if verdict(r, tick) == "ADOPT"}
    # Cost counts scheduled consumer work only; other stream has its own ledger.
    checked = sum(r[0] == "old" and r[2] <= tick for r in rows)
    return state(tick, cert), usable, checked + len(usable)

def oracle(row, now):
    g, b, d, _ = row
    boundaries = (
        (g == "old", "OTHER"),
        (b <= d, "INVALID-TIME"),
        (d in range(-2, now + 1), "NOT-VISIBLE"),
        (b in set(range(5)), "OUTSIDE-SOURCE"),
        (d in range(8), "AFTER-CUTOFF"),
    )
    return next((reason for yes, reason in boundaries if not yes), "ADOPT")

def main():
    baseline = view(ROWS, 8, 8)
    checks = (
        view(ROWS, 0, 8) == ("ACTIVE", {0: 0}, 2),
        view(ROWS, 5, 8) == ("DRAIN", {0: 0, 2: 2}, 5),
        view(ROWS, 6, 8) == ("DRAIN", {0: 0, 2: 2, 4: 3}, 7),
        baseline == ("TERMINATED", {0: 0, 2: 2, 4: 3}, 8),
        view(ROWS, 8, None) == ("UNCLOSED", baseline[1], 8),
        view(ROWS, 8, 7) == ("UNCLOSED", baseline[1], 8),
        view(ROWS, 9, 9) == baseline,
        verdict(ROWS[3], 8) == "AFTER-CUTOFF",
        verdict(ROWS[4], 8) == "OUTSIDE-SOURCE",
        verdict(ROWS[5], 8) == "OTHER" and ROWS[5][3] == 0,
        verdict(("old", 4, 3, 0), 8) == "INVALID-TIME",
        view(tuple(reversed(ROWS)), 8, 8) == baseline,
    )
    need(all(checks), "fixed checks")
    n = 0
    for g, b, d, t in product(("old", "new"), range(-2, 11), range(-2, 11), range(-2, 11)):
        r = g, b, d, 9
        need(verdict(r, t) == oracle(r, t), (r, t))
        n += 1
    print("old production [0,5), drain arrival <8; old points 0:0,2:2,4:3; certificate present/absent gives TERMINATED/UNCLOSED")
    print(f"12 fixed checks; {n} independent calendar comparisons; synthetic only")

if __name__ == "__main__":
    main()
