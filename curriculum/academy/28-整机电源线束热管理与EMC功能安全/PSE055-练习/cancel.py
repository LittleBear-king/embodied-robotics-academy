from fractions import Fraction
from itertools import product


def check(x, a, b, c):
    if any(type(value) not in (int, Fraction) for value in (x, a, b, c)):
        raise ValueError("exact classroom real rational only")


def original(x, a, b, c):
    check(x, a, b, c)
    numerator = (x-a)*(x-b)
    denominator = (x-a)*(x-c)
    if denominator == 0:
        return None
    return Fraction(numerator, denominator)


def reduction(x, a, b, c):
    check(x, a, b, c)
    if x in (a, c):
        return None
    return Fraction(x-b, x-c)


def incorrect(x, a, b, c):
    if x == c:
        return None
    return Fraction(x-b, x-c)


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def main():
    grid = tuple(map(Fraction, range(-3, 4))) + (Fraction(-1, 2), Fraction(3, 2))
    domain, equal, wrong = 0, 0, 0
    for x, a, b, c in product(grid, repeat=4):
        answer = original(x, a, b, c)
        require(answer == reduction(x, a, b, c), "exact agreement")
        value = incorrect(x, a, b, c)
        domain += answer is None
        equal += answer is not None
        wrong += answer != value
        require((answer != value) == (x == a and x != c), "domain hole")
    require((domain, equal, wrong) == (1377, 5184, 648), "finite totals")
    for args, expected in [
            ((1, 1, 0, 2), None),
            ((0, 1, 0, 2), Fraction(0)),
            ((3, 1, 2, 2), Fraction(1)),
            ((1, 1, 1, 1), None),
            ((Fraction(1, 2), 1, 0, 2), Fraction(-1, 3))]:
        require(original(*args) == reduction(*args) == expected, "example")
    for bad in [(True, 0, 1, 2), (0, 1.0, 1, 2), ("0", 0, 1, 2)]:
        for algorithm in (original, reduction):
            try:
                algorithm(*bad)
            except ValueError:
                pass
            else:
                raise RuntimeError("bad input")
    print("PSE055 fictional rational grid=6561 undefined=1377 defined=5184")
    print("bare-reduction violations=648 worked=5 malformed=3")


if __name__ == "__main__":
    main()
