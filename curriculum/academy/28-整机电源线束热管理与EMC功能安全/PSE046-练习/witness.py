"""Three fictional clerk folios; no real logs or observations."""
from itertools import combinations, product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(rows):
    require(len(rows) == 3, "source-count")
    require(len({r for r, _ in rows}) == 3, "source-id")
    require(all(len(w) == 2 and set(w) <= set("XY") for _, w in rows), "alphabet")


def full_majority(rows):
    validate(rows)
    words = [w for _, w in rows]
    return frozenset(w for w in words if words.count(w) >= 2)


def leave_one_out(rows):
    validate(rows)
    return frozenset(x for (_, x), (_, y) in combinations(rows, 2) if x == y)


def by_column(rows):
    validate(rows)
    return "".join(max("XY", key=col.count) for col in zip(*(w for _, w in rows)))


def test():
    words = ["".join(w) for w in product("XY", repeat=2)]
    n = 0
    for triple in product(words, repeat=3):
        rows = list(zip(("a", "b", "c"), triple))
        x = full_majority(rows)
        require(x == leave_one_out(rows), "witness-disagreement")
        if x:
            require(x == {by_column(rows)}, "column-projection")
        n += 1
    conflict = [("a", "XX"), ("b", "XY"), ("c", "YX")]
    require(not full_majority(conflict) and by_column(conflict) == "XX", "column-counterexample")
    for rows, reason in [([("a", "XX")], "source-count"),
                         ([("a", "XX"), ("a", "XX"), ("b", "XX")], "source-id"),
                         ([("a", "XX"), ("b", "XX"), ("c", "XZ")], "alphabet")]:
        for f in (full_majority, leave_one_out):
            try:
                f(rows)
            except ValueError as exc:
                require(str(exc) == reason, "wrong-reason")
            else:
                raise RuntimeError("bad classroom input")
    print(f"fictional clerk triples: {n}; projection contrast: 1; negative cases: 3")


if __name__ == "__main__":
    test()
