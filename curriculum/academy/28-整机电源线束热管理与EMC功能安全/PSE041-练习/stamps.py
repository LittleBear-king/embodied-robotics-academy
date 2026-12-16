"""Synthetic classroom stamp scores; no hardware, I/O, or measured data."""
from fractions import Fraction as F
from itertools import product

CELLS = [(0, 0), (1, 0), (0, 1), (1, 1)]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def validate(values):
    require(set(values) <= set(CELLS), "unknown-cell")
    require(len(values) == 4, "incomplete-table")


def corner_differences(values):
    validate(values)
    a, b, c, d = (values[z] for z in CELLS)
    return a, b - a, c - a, d - b - c + a


def centered(values):
    validate(values)
    s = [sum(F(y) * u for ((x, z), y), u in zip(values.items(), kernel))
         for kernel in zip(*((1, 2*x-1, 2*z-1, (2*x-1)*(2*z-1)) for x, z in values))]
    a, b, c, d = (x / 4 for x in s)
    return a-b-c+d, 2*b-2*d, 2*c-2*d, 4*d


def score(coeff, card):
    a, b, c, d = coeff
    x, y = card
    return a+b*x+c*y+d*x*y


def average(cards, coeff):
    require(cards, "empty-story")
    require(all(x in CELLS for x in cards), "unknown-cell")
    return F(sum(score(coeff, row) for row in cards), len(cards))


def test():
    count = 0
    for z in product(range(-2, 3), repeat=4):
        data = dict(zip(CELLS, z))
        recipe = corner_differences(data)
        require(recipe == centered(data), "coefficient-mismatch")
        require(all(score(recipe, k) == v for k, v in data.items()), "reconstruction")
        count += 1
    conf = (2, 1, 2, 4)
    grouped = [(0, 0), (1, 1)]
    separated = [(1, 0), (0, 1)]
    require(average(grouped, conf) == F(11, 2), "joint-pattern")
    require(average(separated, conf) == F(7, 2), "separated-pattern")
    hidden = (2, 1, 2, 0)
    require(all(score(conf, cell) == score(hidden, cell) for cell in CELLS[:3]), "three-cells")
    require(score(conf, (1, 1)) != score(hidden, (1, 1)), "fourth-cell")
    for f, obj, reason in [(centered, {(0, 0): 2, (1, 0): 3, (0, 1): 4}, "incomplete-table"),
                            (corner_differences, {(2, 0): 3}, "unknown-cell"),
                            (lambda o: average(o, conf), [], "empty-story")]:
        try:
            f(obj)
        except ValueError as exc:
            require(str(exc) == reason, "wrong-error")
        else:
            raise RuntimeError("invalid exercise input")
    print(f"fictional score tables: {count}; joint/hidden controls: 2; negative inputs: 3")


if __name__ == "__main__":
    test()
