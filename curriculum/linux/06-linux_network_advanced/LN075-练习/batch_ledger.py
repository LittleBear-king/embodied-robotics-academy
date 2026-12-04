from itertools import product

A = (2, "A", "OK")
B = (2, "B", "ERR")
C = (2, "C", "OK")
OLD = (1, "A", "OK")

def need(ok, why):
    if not ok:
        raise RuntimeError(why)

def simulate(schedule):
    remaining = []
    journal = []
    for arrival, limit, fault in schedule:
        remaining.extend(arrival)
        if fault:
            journal.append(("FAIL", (), tuple(remaining)))
        elif type(limit) is not int or limit < 1:
            journal.append(("INVALID", (), tuple(remaining)))
        else:
            batch = tuple(remaining[:limit])
            del remaining[:limit]
            journal.append(("READ", batch, tuple(remaining)))
    return tuple(journal)

def oracle(schedule):
    full = [row for added, _, _ in schedule for row in added]
    previous = ready = 0
    out = []
    for added, limit, fault in schedule:
        ready += len(added)
        if fault or limit < 1:
            end = previous
            kind = "FAIL" if fault else "INVALID"
        else:
            end = min(previous + limit, ready)
            kind = "READ"
        take = tuple(item for i, item in enumerate(full) if previous <= i < end)
        rest = tuple(item for i, item in enumerate(full) if end <= i < ready)
        out.append((kind, take, rest))
        previous = end
    return tuple(out)

def classify(journal):
    seen = set()
    ok, err, stale, duplicate = [], [], [], []
    for kind, batch, _ in journal:
        if kind != "READ":
            continue
        for generation, name, status in batch:
            if generation != 2:
                stale.append(name)
            elif name in seen:
                duplicate.append(name)
            else:
                seen.add(name)
                (ok if status == "OK" else err).append(name)
    return tuple(ok), tuple(err), tuple(stale), tuple(duplicate)

def main():
    none = ()
    small = simulate((((A, B), 2, False),))
    big = simulate((((A, B, C), 2, False),))
    checks = (
        small == (("READ", (A, B), ()),),
        big == (("READ", (A, B), (C,)),),
        classify(big) == (("A",), ("B",), (), ()),
        simulate((((A,), 2, False), ((B,), 2, False))) ==
        (("READ", (A,), ()), ("READ", (B,), ())),
        simulate(((none, 2, False), ((A,), 2, False))) ==
        (("READ", (), ()), ("READ", (A,), ())),
        simulate((((A, B), 2, True), (none, 2, False))) ==
        (("FAIL", (), (A, B)), ("READ", (A, B), ())),
        simulate((((A,), 0, False), (none, 1, False))) ==
        (("INVALID", (), (A,)), ("READ", (A,), ())),
        classify(simulate((((OLD, A, A), 3, False),))) ==
        (("A",), (), ("A",), ("A",)),
        simulate((((A, B), 1, False), (none, 1, False), (none, 1, False))) ==
        (("READ", (A,), (B,)), ("READ", (B,), ()), ("READ", (), ())),
        simulate((((A, B), 2, False), (none, 2, False)))[1] ==
        ("READ", (), ()),
    )
    need(all(checks), "fixed contrasts")
    n = 0
    for presence, limits, faults in product(
        tuple(product((False, True), repeat=3)),
        tuple(product((0, 1, 2, 3), repeat=3)),
        tuple(product((False, True), repeat=3)),
    ):
        schedule = tuple(((ticket,) if exists else (), cap, fail)
                         for exists, ticket, cap, fail in zip(presence, (A, B, C), limits, faults))
        actual = simulate(schedule)
        need(actual == oracle(schedule), schedule)
        need(sum(len(batch) for _, batch, _ in actual) + len(actual[-1][2]) == sum(presence), schedule)
        n += 1
    print("same requested 2 returned 2: remainder 0/1; one success and one error item")
    print("short/empty applies only to the current poll; pull failure is not empty; stale or duplicate not new successes")
    print(f"10 fixed checks; {n} independent batch-calendar comparisons; synthetic only")

if __name__ == "__main__":
    main()
