from itertools import product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(domain, key, entries):
    lo, hi = domain
    require(type(lo) is int and type(hi) is int and lo <= hi, "domain")
    require(len(key) == 2 and all(type(x) is str and x for x in key), "key")
    require(all(len(k) == 2 and all(type(x) is str and x for x in k)
                and kind in ("lower", "upper") and type(v) is int
                and type(included) is bool and type(origin) is str and origin
                for k, kind, v, included, origin in entries), "entry")


def exhaustive(domain, key, entries):
    validate(domain, key, entries)
    missing = tuple(d for d in ("lower", "upper")
                    if not any(k == key and kind == d for k, kind, *_ in entries))
    others = tuple(sorted({k for k, *_ in entries if k != key}))
    if missing:
        return "incomplete", missing, others, ()
    possible = []
    for candidate in range(domain[0], domain[1] + 1):
        if all(k != key or (
                (candidate > v or (included and candidate == v)) if d == "lower"
                else (candidate < v or (included and candidate == v))
        ) for k, d, v, included, _ in entries):
            possible.append(candidate)
    return ("defined" if possible else "empty"), (), others, tuple(possible)


def intersect(domain, key, entries):
    validate(domain, key, entries)
    lows, highs, others = [], [], set()
    for k, d, v, included, _ in entries:
        if k != key:
            others.add(k)
        elif d == "lower":
            lows.append(v + int(not included))
        else:
            highs.append(v - int(not included))
    missing = tuple(d for d, group in (("lower", lows), ("upper", highs)) if not group)
    if missing:
        return "incomplete", missing, tuple(sorted(others)), ()
    lo, hi = max(domain[0], *lows), min(domain[1], *highs)
    result = tuple(range(lo, hi + 1))
    return ("defined" if result else "empty"), (), tuple(sorted(others)), result


def main():
    k, old, other = ("page", "r2"), ("page", "r1"), ("note", "r2")

    def row(d, v, included, key=k):
        return key, d, v, included, "fictional-note"

    samples = (
        ((row("lower", 0, False), row("upper", 2, True)),
         ("defined", (), (), (1, 2))),
        ((row("lower", 1, True), row("upper", 1, False)),
         ("empty", (), (), ())),
        ((row("lower", 0, True), row("upper", 3, True, old)),
         ("incomplete", ("upper",), (old,), ())),
        ((row("lower", 2, True, other),), ("incomplete", ("lower", "upper"), (other,), ())),
        ((row("lower", -1, True), row("lower", 1, True), row("upper", 3, True)),
         ("defined", (), (), (1, 2, 3))),
    )
    for rows, expected in samples:
        require(exhaustive((-2, 3), k, rows) == intersect((-2, 3), k, rows)
                == expected, "worked")
    choices = (None, *((val, inc) for val, inc in product(range(-2, 3), (False, True))))
    count = 0
    for settings in product(choices, repeat=4):
        rows = tuple(row(d, *spec) for d, spec in
                     zip(("lower", "lower", "upper", "upper"), settings) if spec is not None)
        rows += (row("upper", 2, True, old),)
        got = exhaustive((-1, 1), k, rows)
        require(got == intersect((-1, 1), k, rows[::-1]+rows), "finite audit")
        count += 1
    for method in (exhaustive, intersect):
        for domain, key, rows in (((1, 0), k, ()), ((0, 1), ("", "r2"), ()),
                                  ((0, 1), k, ((k, "upper", 1, True, ""),))):
            try:
                method(domain, key, rows)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(samples)} finite_cases={count} negatives=6 exact=1")


if __name__ == "__main__":
    main()
