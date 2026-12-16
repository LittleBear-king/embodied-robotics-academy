"""Exact peak uncertainty in invented two-by-two paper tile counts."""
from itertools import product


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(r, c):
    require(len(r) == len(c) == 2, "shape")
    require(all(x >= 0 for x in r+c), "negative")
    require(sum(r) == sum(c), "incompatible")


def analytic(r, c):
    validate(r, c)
    lo, hi = max(0, c[0]-r[1]), min(r[0], c[0])
    plus, minus = max(0, r[1]-c[0]), max(r[0], c[0])

    def top(x):
        return max(x+plus, minus-x)

    middle = (minus-plus) // 2
    left = min(hi, max(lo, middle))
    right = min(hi, max(lo, middle+1))
    return min(top(left), top(right)), max(top(lo), top(hi))


def enumerate_original(r, c):
    validate(r, c)
    verdicts = []
    for a, b, d in product(range(r[0]+1), range(r[0]+1), range(r[1]+1)):
        e = r[1] - d
        if a + b == r[0] and a + d == c[0] and b + e == c[1]:
            verdicts.append(max(a, b, d, e))
    require(bool(verdicts), "empty-fiber")
    return min(verdicts), max(verdicts)


def test():
    n = 0
    for total in range(11):
        for left, upper in product(range(total+1), repeat=2):
            r, c = (upper, total-upper), (left, total-left)
            require(analytic(r, c) == enumerate_original(r, c), "cross-check")
            require(analytic(r, c) == analytic(c, r), "transpose")
            n += 1
    require(analytic((4, 4), (4, 4)) == (2, 4), "even-case")
    require(analytic((3, 1), (0, 4)) == (3, 3), "forced-case")
    require(analytic((3, 3), (3, 3)) == (2, 3), "odd-case")
    for r,c,msg in (((1,), (1, 0), "shape"), ((-1, 2), (1, 0), "negative"),
                   ((1, 1), (1, 0), "incompatible")):
        try:
            analytic(r, c)
        except ValueError as exc:
            require(str(exc) == msg, "wrong-error")
        else:
            raise RuntimeError("invalid fictional margins")
    print(f"fictional tile margins: {n}; worked contrasts: 3; negative cases: 3")


if __name__ == "__main__":
    test()
