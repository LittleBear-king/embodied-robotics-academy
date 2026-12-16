"""Offline counts for a fictitious card booklet; all labels are invented."""

from collections import Counter
from fractions import Fraction
from itertools import product


def check(condition, evidence):
    if not condition:
        raise RuntimeError(evidence)


def validate(ref, answers):
    if not ref or len(answers) != len(ref):
        raise ValueError("need equal, nonempty columns")
    if any(type(v) is not int or v not in (0, 1) for v in ref):
        raise ValueError("invalid reference label")
    if any(v is not None and (type(v) is not int or v not in (0, 1)) for v in answers):
        raise ValueError("invalid candidate label")


def sequential(ref, answers):
    validate(ref, answers)
    c = e = u = 0
    for r, a in zip(ref, answers):
        if a is None:
            u += 1
        elif a == r:
            c += 1
        else:
            e += 1
    return c, e, u


def cross_table(ref, answers):
    cells = Counter(zip(ref, answers))
    return (
        cells[(0, 0)] + cells[(1, 1)],
        cells[(0, 1)] + cells[(1, 0)],
        cells[(0, None)] + cells[(1, None)],
    )


def rates(counts):
    c, e, u = counts
    a, n = c + e, c + e + u
    return Fraction(c, a) if a else None, Fraction(a, n), Fraction(c, n)


def review(ref, answers):
    counts = sequential(ref, answers)
    check(counts == cross_table(ref, answers) and sum(counts) == len(ref), (ref, answers))
    p, k, y = rates(counts)
    if p is None:
        check(k == y == 0, "unanswered boundary")
    else:
        check(k * p == y, "denominator identity")
    return counts


def choose(cases, capacity, wrong_price, defer_price):
    loss = {key: wrong_price * e + defer_price * u
            for key, (_, e, u) in cases.items() if u <= capacity}
    return tuple(k for k in sorted(loss) if loss[k] == min(loss.values()))


def main():
    reference = tuple(i % 2 for i in range(12))
    a = reference[:3] + (None,) * 9
    b = tuple(1 - r if i < 2 else r for i, r in enumerate(reference))
    c = (1 - reference[0],) + reference[1:8] + (None,) * 4
    cases = {name: review(reference, answers) for name, answers in zip("ABC", (a, b, c))}
    check(cases == {"A": (3, 0, 9), "B": (10, 2, 0), "C": (7, 1, 4)}, "manual counts")
    print("counts A=3/0/9 B=10/2/0 C=7/1/4")
    check(rates(cases["C"]) == (Fraction(7, 8), Fraction(2, 3), Fraction(7, 12)), "manual C rates")
    check(rates(review(reference, (None,) * 12)) == (None, 0, 0), "manual all unanswered")
    for wrong_price, expected in ((5, ("C",)), (4, ("B", "C")), (2, ("B",))):
        check(choose(cases, 4, wrong_price, 1) == expected, ("decision", wrong_price))
    print("capacity 4; wrong prices 5/4/2: C BC B; all-unanswered accuracy undefined")
    invalid = 0
    for r, a in (((), ()), ((0, 1), (0,)), ((0,), (9,))):
        try:
            review(r, a)
        except ValueError:
            invalid += 1
        else:
            raise RuntimeError("invalid cards accepted")
    checked = 0
    for ref in product((0, 1), repeat=4):
        for ans in product((0, 1, None), repeat=4):
            review(ref, ans)
            checked += 1
    check((checked, invalid) == (1296, 3), "wrong matrix coverage")
    print(f"four-card matrices={checked}; bad inputs rejected={invalid}")


if __name__ == "__main__":
    main()
