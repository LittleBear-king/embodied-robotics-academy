from itertools import product

# All times are integer marks on an invented timeline, not clock readings.
CONTRACT = {
    ("A", 7): ("R", 100, 101, 3),
    ("B", 7): ("R", 98, 100, 8),
}


def map_event(row, ref, generation, cycle):
    node, gen, index, kind, local, residual = row
    binding = CONTRACT.get((node, gen))
    if gen != generation or index != cycle or not binding or binding[0] != ref:
        return None
    if kind != "latch" or residual < 0:
        return None
    _, correction_lo, correction_hi, phase = binding
    return (local + correction_lo - residual - phase,
            local + correction_hi + residual - phase)


def judge(a, b, tol):
    if a is None or b is None:
        return None, "UNKNOWN"
    lo, hi = b[0] - a[1], b[1] - a[0]
    if -tol <= lo <= hi <= tol:
        status = "WITHIN"
    elif hi < -tol or lo > tol:
        status = "OUTSIDE"
    else:
        status = "UNKNOWN"
    return (lo, hi), status


def compare(a, b, ref="R", generation=7, cycle=4, tol=3):
    if (a[0], b[0]) != ("A", "B"):
        return None, "UNKNOWN"
    return judge(map_event(a, ref, generation, cycle),
                 map_event(b, ref, generation, cycle), tol)


def main():
    a = ("A", 7, 4, "latch", 303, 0)
    b = ("B", 7, 4, "latch", 310, 0)
    def d(**kwargs):
        values = dict(zip(("node", "gen", "index", "kind", "local", "residual"), b))
        values.update(kwargs)
        return tuple(values.values())

    fixed = [
        (compare(a, b), ((-1, 2), "WITHIN")),
        (compare(a, b, tol=2), ((-1, 2), "WITHIN")),
        (compare(a, b, tol=1), ((-1, 2), "UNKNOWN")),
        (compare(a, d(local=316)), ((5, 8), "OUTSIDE")),
        (compare(a, d(local=304)), ((-7, -4), "OUTSIDE")),
        (compare(a, d(local=314)), ((3, 6), "UNKNOWN")),
        (compare(a, d(local=308)), ((-3, 0), "WITHIN")),
        (compare(a, d(local=307)), ((-4, -1), "UNKNOWN")),
        (compare(a, d(residual=1)), ((-2, 3), "WITHIN")),
        (compare(a, d(residual=2)), ((-3, 4), "UNKNOWN")),
        (compare(a, d(residual=-1)), (None, "UNKNOWN")),
        (compare(a, d(gen=6)), (None, "UNKNOWN")),
        (compare(a, d(index=3)), (None, "UNKNOWN")),
        (compare(a, d(kind="trigger")), (None, "UNKNOWN")),
        (compare(a, d(kind="host_receive")), (None, "UNKNOWN")),
        (compare(a, d(node="A")), (None, "UNKNOWN")),
        (compare(a, b, ref="S"), (None, "UNKNOWN")),
        (compare(a, b, generation=8), (None, "UNKNOWN")),
    ]
    for i, (actual, expected) in enumerate(fixed, 1):
        if actual != expected:
            raise AssertionError((i, actual, expected))

    grid = 0
    for al, bl, ar, br, tol in product(range(300, 308), range(305, 317),
                                        range(4), range(4), range(6)):
        offsets = {bl + cb + rb - 8 - (al + ca + ra - 3)
                   for cb, rb, ca, ra in product((98, 99, 100), range(-br, br+1),
                                                 (100, 101), range(-ar, ar+1))}
        satisfaction = {abs(x) <= tol for x in offsets}
        expected = ((min(offsets), max(offsets)), "WITHIN" if satisfaction == {True}
                    else "OUTSIDE" if satisfaction == {False} else "UNKNOWN")
        actual = compare((*a[:4], al, ar), d(local=bl, residual=br), tol=tol)
        if actual != expected:
            raise AssertionError((al, bl, ar, br, tol, actual, expected))
        grid += 1
    print("SYNTHETIC ONLY: DC paper event ledger; no interfaces, clocks or frames")
    print(f"PASS: {len(fixed)} fixed cases; {grid} independent event-grid contrasts")


if __name__ == "__main__":
    main()
