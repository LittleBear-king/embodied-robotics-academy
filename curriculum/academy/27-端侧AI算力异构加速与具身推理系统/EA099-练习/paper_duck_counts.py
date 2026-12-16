"""Integer counts on fictional two-column paper stickers only."""

from itertools import product

SYMBOLS = "01?"
FIXTURES = (("11?", "0?0"), ("0?0", "11?"), ("101", "110"),
            ("10?", "1??"), ("?", "0"), ("?", "?"))


def check(condition, evidence):
    if not condition:
        raise RuntimeError(evidence)


def validate(left, right):
    for side in (left, right):
        if not isinstance(side, str) or not side or any(c not in SYMBOLS for c in side):
            raise ValueError("expected nonempty paper columns containing 0, 1, or ?")


def bounds(left, right):
    validate(left, right)
    low = left.count("1") - right.count("1") - right.count("?")
    high = left.count("1") + left.count("?") - right.count("1")
    return low, high


def totals(side):
    choices = ((0, 1) if c == "?" else (int(c),) for c in side)
    return {sum(p) for p in product(*choices)}


def exact_differences(left, right):
    return {x - y for x in totals(left) for y in totals(right)}


def from_bounds(low, high):
    if low > 0:
        return "left"
    if high < 0:
        return "right"
    if low == high == 0:
        return "equal"
    return "pending"


def review(left, right):
    low, high = bounds(left, right)
    actual = exact_differences(left, right)
    check(actual == set(range(low, high + 1)), ("reachable differences", left, right, actual))
    signs = {"left" if d > 0 else "right" if d < 0 else "equal" for d in actual}
    outcome = signs.pop() if len(signs) == 1 else "pending"
    check(from_bounds(low, high) == outcome, ("outcome disagreement", left, right))
    return low, high, outcome


def main():
    expected = ((1, 3, "left"), (-3, -1, "right"), (0, 0, "equal"),
                (-2, 1, "pending"), (0, 1, "pending"), (-1, 1, "pending"))
    results = tuple(review(l, r) for l, r in FIXTURES)
    check(results == expected, "fixed paper answers")
    check(review("0", "0")[2] == "equal" and review("1", "0")[2] == "left", "resolved boundary")
    for left, right in FIXTURES:
        low, high, _ = review(left, right)
        check(review(right, left)[:2] == (-high, -low), ("mirror", left, right))
        check(review(left[::-1], right[::-1]) == review(left, right), "internal order")
    print("fixed: " + " ".join(outcome for _, _, outcome in results))
    print("strict endpoints, mirrored sides and resolved unknown checked")
    rejected = 0
    for left, right in (("", "0"), ("x", "0"), (9, "1")):
        try:
            review(left, right)
        except ValueError:
            rejected += 1
        else:
            raise RuntimeError("invalid paper strip accepted")
    strips = tuple("".join(s) for n in range(1, 4) for s in product(SYMBOLS, repeat=n))
    count = 0
    for left, right in product(strips, repeat=2):
        review(left, right)
        count += 1
    check((len(strips), count, rejected) == (39, 1521, 3), "wrong matrix size")
    print(f"strip pairs={count}; invalid sheets rejected={rejected}")


if __name__ == "__main__":
    main()
