from fractions import Fraction
from itertools import product

CUT = Fraction(1, 2)


def checked(rows):
    if not rows:
        raise ValueError("empty classroom catalogue")
    for good, total in rows:
        if type(good) is not int or type(total) is not int or not 0 <= good <= total or total == 0:
            raise ValueError("invalid fictional row")


def direct(rows, cut=CUT):
    checked(rows)
    each = [Fraction(good, total) for good, total in rows]
    entire = Fraction(sum(good for good, _ in rows), sum(total for _, total in rows))
    return (entire >= cut, all(v >= cut for v in each), any(v >= cut for v in each))


def tally(rows, cut=CUT):
    checked(rows)
    numerator, denominator = cut.numerator, cut.denominator
    margins = tuple(denominator * good - numerator * total for good, total in rows)
    return (sum(margins) >= 0, min(margins) >= 0, max(margins) >= 0)


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def main():
    cases = [
        (((1, 1), (1, 5)), (False, False, True)),
        (((0, 1), (4, 5)), (True, False, True)),
        (((0, 1), (1, 1)), (True, False, True)),
        (((1, 2), (2, 4)), (True, True, True)),
        (((0, 2), (1, 3)), (False, False, False)),
    ]
    for rows, expected in cases:
        require(direct(rows) == tally(rows) == expected, "worked case")
    rows = tuple((a, n) for n in range(1, 5) for a in range(n + 1))
    outcomes = set()
    groups = 0
    for size in range(1, 4):
        for sample in product(rows, repeat=size):
            d = direct(sample)
            require(d == tally(sample), "independent comparison")
            require(d[1] <= d[0] <= d[2], "implication")
            require(d == direct(sample[::-1]), "ordering")
            require(d == tally(tuple((3*a, 3*n) for a, n in sample)), "replication")
            outcomes.add(d)
            groups += 1
    require(groups == 2954 and len(outcomes) == 4, "finite coverage")
    for sample in [(), ((0, 0),), ((3, 2),), ((-1, 2),), ((True, 2),)]:
        for f in (direct, tally):
            try:
                f(sample)
            except ValueError:
                pass
            else:
                raise RuntimeError("invalid row accepted")
    print("PSE054 fictional catalogues=2954 reachable_signatures=4")
    print("worked=5 malformed=5 permutation_and_replication=yes")


if __name__ == "__main__":
    main()
