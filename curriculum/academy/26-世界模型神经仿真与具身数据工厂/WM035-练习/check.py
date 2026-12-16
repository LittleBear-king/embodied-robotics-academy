"""WM035: rational arithmetic and rectangle enumeration on fictional paper."""
from dataclasses import dataclass
from fractions import Fraction as F
from itertools import product
from math import floor


@dataclass(frozen=True)
class Grid:
    key: tuple[str, str, str]  # frame, epoch, convention
    nx: int
    ny: int
    ox: F
    oy: F
    sx: F
    sy: F
    ex: int
    ey: int

    def validate(self):
        if not (type(self.key) is tuple and len(self.key) == 3
                and all(type(k) is str and k for k in self.key)):
            raise ValueError("complete key required")
        if not (type(self.nx) is int and self.nx > 0 and type(self.ny) is int and self.ny > 0):
            raise ValueError("positive integer dimensions required")
        if not all(type(a) is F for a in (self.ox, self.oy, self.sx, self.sy)):
            raise ValueError("explicit rational coordinates required")
        if not (self.sx > 0 and self.sy > 0 and
                type(self.ex) is int and self.ex in (-1, 1) and
                type(self.ey) is int and self.ey in (-1, 1)):
            raise ValueError("spacing/sign contract")


def check(condition, clue):
    if not condition:
        raise RuntimeError(clue)


def owner_formula(g, key, x, y):
    g.validate()
    if key != g.key:
        return ("wrong-key",)
    if type(x) is not F or type(y) is not F:
        raise ValueError("explicit rational point required")
    u = g.ex * (x - g.ox) / g.sx
    v = g.ey * (y - g.oy) / g.sy
    i, j = floor(u), floor(v)
    if i < 0 or i >= g.nx or j < 0 or j >= g.ny:
        return ("outside",)
    return "cell", i, j


def rectangle(g, i, j):
    x0 = g.ox + g.ex * g.sx * i
    x1 = x0 + g.ex * g.sx
    y0 = g.oy + g.ey * g.sy * j
    y1 = y0 + g.ey * g.sy
    return x0, x1, y0, y1


def owner_scan(g, key, x, y):
    # This track compares exact world edge pairs, without dividing or taking floor.
    g.validate()
    if key != g.key:
        return ("wrong-key",)
    if type(x) is not F or type(y) is not F:
        raise ValueError("explicit rational point required")
    matches = []
    for i, j in product(range(g.nx), range(g.ny)):
        a, b, c, d = rectangle(g, i, j)
        xin = a <= x < b if a < b else b < x <= a
        yin = c <= y < d if c < d else d < y <= c
        if xin and yin:
            matches.append((i, j))
    check(len(matches) <= 1, "owner rectangles overlapped")
    return ("outside",) if not matches else ("cell", *matches[0])


def centers(g, i, j):
    if (type(i) is not int or type(j) is not int or not 0 <= i < g.nx
            or not 0 <= j < g.ny):
        raise ValueError("cell index outside")
    return (g.ox + g.ex * g.sx * (i + F(1, 2)),
            g.oy + g.ey * g.sy * (j + F(1, 2)))


def possible_by_closure(g, key, left, right, bottom, top):
    g.validate()
    if key != g.key:
        return ("wrong-key",)
    if (not all(type(v) is F for v in (left, right, bottom, top))
            or left > right or bottom > top):
        raise ValueError("invalid closed uncertainty box")
    cells = []
    for i, j in product(range(g.nx), range(g.ny)):
        a, b, c, d = rectangle(g, i, j)
        u, v = sorted((a, b))
        w, z = sorted((c, d))
        if max(left, u) <= min(right, v) and max(bottom, w) <= min(top, z):
            cells.append((i, j))
    return tuple(cells)


def exact_count(length, step):
    if type(length) is not F or type(step) is not F or length <= 0 or step <= 0:
        raise ValueError("positive rational span and step required")
    num = length / step
    if num.denominator != 1:
        raise ValueError("span cannot be tiled by uniform whole cells")
    return int(num)


def rejects(thunk, label):
    try:
        thunk()
    except ValueError:
        return
    raise RuntimeError("expected rejection: " + label)


def main():
    key = ("paper-frame", "sheet-07", "corner-axis-v1")
    g = Grid(key, 3, 2, F(-2), F(7, 3), F(2, 3), F(5, 4), 1, -1)
    expected = F(-1), F(11, 24)
    check(centers(g, 1, 1) == expected, "worked center fixture")
    check(owner_formula(g, key, *expected) == ("cell", 1, 1), "center roundtrip")
    check(owner_scan(g, key, *expected) == ("cell", 1, 1), "reference center")
    # Both logical axes hit an internal boundary. Half-open owner remains unique.
    cross = F(-4, 3), F(13, 12)
    check(owner_formula(g, key, *cross) == ("cell", 1, 1), "edge ownership sign")
    closed = possible_by_closure(g, key, cross[0], cross[0], cross[1], cross[1])
    check(closed == ((0, 0), (0, 1), (1, 0), (1, 1)), "touching is not ownership")
    p = g.ox - g.sx / 3, g.oy
    check(owner_formula(g, key, *p) == ("outside",) and int(F(-1, 3)) == 0,
          "negative truncation is an incorrect owner")
    check(owner_formula(g, key, g.ox + 3*g.sx, g.oy) == ("outside",), "far edge excluded")
    check(owner_formula(g, key, g.ox, g.oy) == ("cell", 0, 0), "oriented origin included")
    check(owner_formula(g, ("paper-frame", "sheet-08", "corner-axis-v1"), *expected)
          == ("wrong-key",), "old epoch cannot identify new sheet")
    check(owner_scan(g, ("paper-frame", "sheet-07", "center-axis-v2"), *expected)
          == ("wrong-key",), "corner/center distinction is keyed")
    check(exact_count(F(10, 3), F(2, 3)) == 5, "noninteger lengths can tile exactly")
    rejects(lambda: exact_count(F(7, 3), F(1)), "nonintegral cell count")
    rejects(lambda: owner_formula(g, key, -1.0, F(1)), "binary float not explicit")
    rejects(lambda: centers(g, -1, 0), "negative index is not last cell")
    rejects(lambda: centers(g, True, 0), "Boolean is not grid index")
    total = 0
    for nx, ny, signs, origins, spacing in product(
        (1, 3), (1, 2), product((-1, 1), repeat=2),
        ((F(0), F(0)), (F(-2), F(7, 3))),
        ((F(1), F(1)), (F(2, 3), F(5, 4)))):
        h = Grid(key, nx, ny, *origins, *spacing, *signs)
        us = tuple(F(k, 6) for k in range(-3, 6 * nx + 4))
        vs = tuple(F(k, 6) for k in range(-3, 6 * ny + 4))
        for u, v in product(us, vs):
            x = h.ox + h.ex * h.sx * u
            y = h.oy + h.ey * h.sy * v
            check(owner_formula(h, key, x, y) == owner_scan(h, key, x, y),
                  (h, x, y))
            total += 1
        for i, j in product(range(nx), range(ny)):
            check(owner_formula(h, key, *centers(h, i, j)) == ("cell", i, j),
                  "generated roundtrip")
    print("worked center:", expected, "edge query:", cross)
    print("half-open owner vs all touching cells:", owner_formula(g, key, *cross), closed)
    print("scanned rational probes:", total)
    print("origin/far edge, negative truncation, fractional span, epoch and flip: checked")


if __name__ == "__main__":
    main()
