"""Independent arithmetic on invented paired paper exercises."""

from collections import Counter
from fractions import Fraction
from itertools import product

FIXTURE = ((1, 4, 5), (2, 5, 6), (3, 6, 6), (4, 7, 8), (5, 10, 11), (6, 15, 8))


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def paired(rows):
    if not rows or any(len(r) != 3 for r in rows):
        raise ValueError("expected nonempty three-column rows")
    if len({r[0] for r in rows}) != len(rows):
        raise ValueError("duplicate index")
    if any(type(v) is not int or v < 0 for _, wide, narrow in rows for v in (wide, narrow)):
        raise ValueError("missing or invalid original count")
    return tuple(narrow - wide for _, wide, narrow in rows)


def explicit(ds):
    values = tuple(abs(x) for x in ds if x != 0)
    return Counter(sum(s * x for s, x in zip(signs, values)) for signs in product((-1, 1), repeat=len(values)))


def folded(ds):
    result = {0: 1}
    for a in (abs(x) for x in ds if x):
        pending = {}
        for v, count in result.items():
            for new in (v + a, v - a):
                pending[new] = pending.get(new, 0) + count
        result = pending
    return result


def tail(ds):
    dist = explicit(ds)
    return sum(count for total, count in dist.items() if total <= sum(ds)), sum(dist.values())


def mean(ds):
    return Fraction(sum(ds), len(ds))


def main():
    ds = paired(FIXTURE)
    check(ds == (1, 1, 0, 1, 1, -7), "manual pairs")
    check(sum(ds) == sum(r[2] for r in FIXTURE) - sum(r[1] for r in FIXTURE), "columns")
    directions = tuple(sum(x * k > 0 if k else x == 0 for x in ds) for k in (-1, 0, 1))
    check(mean(ds) == Fraction(-1, 2) and directions == (1, 1, 4), "manual main")
    mirror = paired(tuple((idx, new, old) for idx, old, new in FIXTURE))
    check(mean(mirror) == Fraction(1, 2), "mirror mean")
    check(tail(ds) == (16, 32) and tail(mirror) == (17, 32), "manual mirror tail")
    check(tail((-1, 1)) == (3, 4) and tail((0,)) == (1, 1), "ties")
    check(paired(tuple(reversed(FIXTURE))) == ds[::-1] and tail(ds[::-1]) == tail(ds), "order")
    leave = tuple(mean(ds[:i] + ds[i + 1:]) for i in range(len(ds)))
    check(leave == tuple(Fraction(n, 5) for n in (-4, -4, -3, -4, -4, 4)), "leave one")
    print("paired mean=-1/2; improved=1 tied=1 worse=4")
    print("left tails=16/32 and 17/32; leave-one directions=5 negative, 1 positive")
    errors = 0
    for rows in ((), (FIXTURE[0], FIXTURE[0]), ((1, 4),)):
        try:
            paired(rows)
        except ValueError:
            errors += 1
        else:
            raise RuntimeError("invalid rows accepted")
    checked = 0
    for length in range(1, 5):
        for fixture in product(range(-2, 3), repeat=length):
            check(explicit(fixture) == folded(fixture), ("distribution mismatch", fixture))
            checked += 1
    check(checked == 780 and errors == 3, "wrong coverage")
    print(f"independent distributions={checked}; invalid tables rejected={errors}")


if __name__ == "__main__":
    main()
