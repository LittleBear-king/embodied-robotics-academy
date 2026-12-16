from itertools import product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(ids, entries, budget):
    require(bool(ids) and len(ids) == len(set(ids)), "identity")
    require(all(len(row) == 3 and all(x is None or type(x) is bool for x in row)
                and k in ids for k, row in entries), "classification row")
    require(type(budget) is int and 0 <= budget <= len(ids), "budget")


def exhaustive(ids, entries, budget):
    validate(ids, entries, budget)
    board = []
    for k in ids:
        seen = {row for key, row in entries if key == k}
        require(len(seen) <= 1, "conflicting row")
        board.extend(next(iter(seen)) if seen else (None, None, None))
    blanks = [i for i, x in enumerate(board) if x is None]
    counts = set()
    for bits in product((False, True), repeat=len(blanks)):
        filled = list(board)
        for i, x in zip(blanks, bits):
            filled[i] = x
        counts.add(sum(any(filled[i:i+3]) for i in range(0, len(filled), 3)))
    lo, hi = min(counts), max(counts)
    status = "within" if hi <= budget else ("above" if lo > budget else "unresolved")
    return tuple(sorted(counts)), status


def aggregate(ids, entries, budget):
    validate(ids, entries, budget)
    seen = {}
    for k, row in entries:
        require(k not in seen or seen[k] == row, "conflicting row")
        seen[k] = row
    definite = set()
    possible = set()
    for k in ids:
        row = seen.get(k, (None, None, None))
        if True in row:
            definite.add(k)
        if not all(x is False for x in row):
            possible.add(k)
    lo, hi = len(definite), len(possible)
    status = "above" if budget < lo else ("unresolved" if budget < hi else "within")
    return tuple(range(lo, hi + 1)), status


def main():
    ids = ("a", "b", "c")
    entries = (("a", (True, True, False)), ("b", (False, False, True)),
               ("c", (False, False, False)))
    tests = (
        (entries, 2, ((2,), "within")),
        (entries, 1, ((2,), "above")),
        (entries[:-1], 2, ((2, 3), "unresolved")),
        (entries[:1]+entries, 2, ((2,), "within")),
        ((("a", (True, None, None)), ("b", (False,)*3), ("c", (False,)*3)),
         1, ((1,), "within")),
    )
    for rows, budget, expected in tests:
        require(exhaustive(ids, rows, budget) == aggregate(ids, rows, budget) == expected,
                "worked")
    statuses = list(product((False, True, None), repeat=3)) + [()]
    cases = 0
    for n in (1, 2):
        names = ids[:n]
        for batch in product(statuses, repeat=n):
            rows = tuple((k, row) for k, row in zip(names, batch) if row)
            for budget in range(n+1):
                require(exhaustive(names, rows, budget)
                        == aggregate(names, rows[::-1] + rows, budget), "finite audit")
                cases += 1
    for method in (exhaustive, aggregate):
        for names, rows, budget in ((("a", "a"), (), 0), (ids, (("z", (True,)*3),), 1),
                                    (ids, entries+(("a", (False,)*3),), 2),
                                    (ids, entries, 4)):
            try:
                method(names, rows, budget)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(tests)} finite_cases={cases} negatives=8 exact=1")


if __name__ == "__main__":
    main()
