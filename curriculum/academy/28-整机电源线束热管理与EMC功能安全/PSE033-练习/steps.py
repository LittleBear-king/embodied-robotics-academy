"""Fit a first-order affine rule to fictional classroom score cards."""
from fractions import Fraction as F
from itertools import product


def require(ok, message):
    if not ok:
        raise ValueError(message)


def diffs(pairs):
    n = len(pairs)
    require(n >= 2, "insufficient")
    num = sum((x - u) * (y - v) for i, (x, y) in enumerate(pairs) for u, v in pairs[:i])
    den = sum((x - u) ** 2 for i, (x, _) in enumerate(pairs) for u, _ in pairs[:i])
    require(den > 0, "rank")
    a = F(num, den)
    b = (sum(y for _, y in pairs) - a * sum(x for x, _ in pairs)) / n
    return a, b


def normal(pairs):
    n = len(pairs)
    require(n >= 2, "insufficient")
    x = sum(a for a, _ in pairs)
    y = sum(b for _, b in pairs)
    xx = sum(a * a for a, _ in pairs)
    xy = sum(a * b for a, b in pairs)
    det = n * xx - x * x
    require(det > 0, "rank")
    return F(n * xy - x * y, det), F(xx * y - x * xy, det)


def pairs(cards):
    require(all(follow == step + 1 for (step, _), (follow, _) in zip(cards, cards[1:])), "step-gap")
    return [(a, b) for (_, a), (_, b) in zip(cards, cards[1:])]


def check():
    count = 0
    for v in product(range(-2, 3), repeat=5):
        p = pairs(list(enumerate(v)))
        if len(set(v[:-1])) == 1:
            continue
        a, b = normal(p)
        require((a, b) == diffs(p), "cross-check")
        err = [y - a * x - b for x, y in p]
        require(sum(err) == 0 and sum(x * e for (x, _), e in zip(p, err)) == 0, "orthogonality")
        count += 1
    require(normal(pairs(list(enumerate([0, 8, 12, 14, 15])))) == (F(1, 2), F(8)), "worked")
    for fun, data, reason in [(normal, [(1, 1), (1, 2)], "rank"),
                              (diffs, [(2, 3)], "insufficient"),
                              (pairs, [(0, 0), (2, 1)], "step-gap")]:
        try:
            fun(data)
        except ValueError as exc:
            require(str(exc) == reason, "reason")
        else:
            raise RuntimeError("accepted inadmissible example")
    print(f"fictional affine score series: {count}; worked case: 1; negative controls: 3")


if __name__ == "__main__":
    check()
