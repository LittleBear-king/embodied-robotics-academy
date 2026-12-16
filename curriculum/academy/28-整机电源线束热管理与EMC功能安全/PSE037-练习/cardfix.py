"""Constant correction of completely invented classroom residuals."""
from itertools import product


def require(ok, code):
    if not ok:
        raise ValueError(code)


def validate(fit, check):
    require(fit, "empty-fit")
    require(check, "empty-check")
    require(len({row[0] for row in fit + check}) == len(fit) + len(check), "reused-card")


def median_interval(values):
    require(values, "empty-fit")
    ordered = sorted(values)
    n = len(ordered)
    return ordered[(n - 1) // 2], ordered[n // 2]


def brute_interval(values):
    require(values, "empty-fit")
    scores = {c: sum(abs(r-c) for r in values) for c in range(min(values)-1, max(values)+2)}
    best = min(scores.values())
    minimizers = [c for c in scores if scores[c] == best]
    return min(minimizers), max(minimizers)


def scoring(fit, check):
    validate(fit, check)
    a, _ = median_interval([given - guess for _, guess, given in fit])
    errors = [given - guess for _, guess, given in check]
    return a, sum(map(abs, errors)), sum(abs(y-a) for y in errors)


def test():
    count = 0
    for n in range(1, 6):
        for values in product(range(-2, 3), repeat=n):
            require(median_interval(values) == brute_interval(values), "cross-check")
            count += 1
    fit = [("a", 3, 5), ("b", 6, 8), ("c", 9, 16)]
    require(scoring(fit, [("d", 4, 7), ("e", 10, 11)]) == (2, 4, 2), "improvement")
    require(scoring(fit, [("x", 4, 4), ("y", 10, 10)]) == (2, 0, 4), "degradation")
    for a, b, reason in (([], [("a", 2, 1)], "empty-fit"),
                         ([("a", 2, 1)], [], "empty-check"),
                         ([("a", 2, 1)], [("a", 3, 5)], "reused-card")):
        try:
            scoring(a, b)
        except ValueError as exc:
            require(str(exc) == reason, "wrong-error")
        else:
            raise RuntimeError("inadmissible fixture")
    print(f"fictional residual lists: {count}; paired checks: 2; negative controls: 3")


if __name__ == "__main__":
    test()
