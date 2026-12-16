from fractions import Fraction as F
from itertools import combinations, product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(y, g, q, w):
    require(len(y) == len(g) >= 2, "frame")
    require(all(type(v) is int and v in (0, 1) for v in y), "outcome")
    require(all(z is None or (type(z) is int and z in (0, 1)) for z in g), "label")
    require(type(q) is int and 0 < q < len(y), "quota")
    require(type(w) is F and 0 <= w <= 1, "weight")
    require(g.count(0) <= q <= g.count(0) + g.count(None), "inconsistent quota")


def enumerate_assignments(y, g, q, w):
    validate(y, g, q, w)
    blanks = tuple(i for i, z in enumerate(g) if z is None)
    fixed = {i for i, z in enumerate(g) if z == 0}
    output = set()
    for ids in combinations(blanks, q - len(fixed)):
        group = fixed | set(ids)
        left = sum(y[i] for i in group)
        right = sum(y[i] for i in range(len(y)) if i not in group)
        output.add(w * F(left, q) + (1 - w) * F(right, len(y) - q))
    return tuple(sorted(output))


def via_counts(y, g, q, w):
    validate(y, g, q, w)
    fixed = sum(v for v, z in zip(y, g) if z == 0)
    pos = sum(v for v, z in zip(y, g) if z is None)
    neg = g.count(None) - pos
    r = q - g.count(0)
    base, slope = (1 - w) * F(sum(y), len(y) - q), w / q - (1 - w) / (len(y) - q)
    low, high = max(0, r - neg), min(r, pos)
    return tuple(sorted({base + slope * (fixed + m) for m in range(low, high + 1)}))


def main():
    examples = (
        ((1, 1, 0, 0), (None,)*4, 2, F(3, 4), (F(1, 4), F(1, 2), F(3, 4))),
        ((1, 1, 0, 0), (None,)*4, 2, F(1, 2), (F(1, 2),)),
        ((1, 0, 0, 0), (0, None, None, 1), 2, F(1, 3), (F(1, 6),)),
        ((0, 0), (None, None), 1, F(1), (F(0),)),
        ((1, 0), (0, 1), 1, F(0), (F(0),)),
    )
    for y, g, q, w, expected in examples:
        require(enumerate_assignments(y, g, q, w) == via_counts(y, g, q, w)
                == expected, "worked")
    accepted = 0
    for n in range(2, 6):
        for y, g in product(product((0, 1), repeat=n), product((0, 1, None), repeat=n)):
            for q in range(max(1, g.count(0)), min(n-1, g.count(0)+g.count(None))+1):
                for w in (F(0), F(1), F(q, n), F(2, 3)):
                    got = enumerate_assignments(y, g, q, w)
                    require(got == via_counts(y, g, q, w), "finite audit")
                    require(got == via_counts(y[::-1], g[::-1], q, w), "paired reversal")
                    accepted += 1
    for method in (enumerate_assignments, via_counts):
        for args in (((1, 0), (0,), 1, F(0)), ((1, 0), (0, 0), 1, F(0)),
                     ((1, 2), (0, 1), 1, F(1)), ((1, 0), (0, 1), 1, F(2))):
            try:
                method(*args)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid input accepted")
    print(f"worked={len(examples)} finite_cases={accepted} negatives=8 exact=1")


if __name__ == "__main__":
    main()
