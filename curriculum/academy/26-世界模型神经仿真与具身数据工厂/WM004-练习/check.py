"""Synthetic catalog arithmetic only; no external data or dependencies."""
from fractions import Fraction
from itertools import product
from math import gcd


def require(value, label):
    if not value:
        raise RuntimeError(label)


SCALES = {"mass": {"kg": 1, "g": 1000}, "length": {"m": 1, "mm": 1000}}


def reference(row):
    result = []
    for key, units in SCALES.items():
        if key not in row:
            result.append(("missing",))
            continue
        item = row[key]
        if item is None:
            result.append(("unknown",))
            continue
        if type(item) is not tuple or len(item) != 3:
            result.append(("invalid",))
            continue
        n, d, unit = item
        if type(n) is not int or type(d) is not int or n < 0 or d <= 0:
            result.append(("invalid",))
            continue
        if type(unit) is not str or unit not in units:
            result.append(("invalid",))
            continue
        q = Fraction(n, d * units[unit])
        result.append(("known", q.numerator, q.denominator))
    return tuple(result)


def independent(row):
    unit_map = {("kg", "mass"): 1, ("g", "mass"): 1000,
                ("m", "length"): 1, ("mm", "length"): 1000}
    out = {"mass": ("missing",), "length": ("missing",)}
    for key, value in row.items():
        if key not in out:
            continue
        if value is None:
            out[key] = ("unknown",)
        elif (type(value) is tuple and len(value) == 3
              and type(value[0]) is int and type(value[1]) is int
              and type(value[2]) is str
              and (value[2], key) in unit_map
              and value[0] >= 0 and value[1] >= 1):
            a = value[0]
            b = value[1] * unit_map[value[2], key]
            factor = gcd(a, b)
            out[key] = ("known", a // factor, b // factor)
        else:
            out[key] = ("invalid",)
    return out["mass"], out["length"]


def main():
    absent = object()
    samples = [absent, None, False, (), (1, 2), [1, 2, "g"]]
    samples += list(product([0, 1, 500, True, -1, 1.0],
                            [0, 1, 3, -2, True],
                            ["kg", "g", "m", "mm", "MM", "?", []]))
    count = 0
    for pair in product(samples, repeat=2):
        row = {k: v for k, v in zip(("mass", "length"), pair) if v is not absent}
        require(reference(row) == independent(row), (pair, "route disagreement"))
        count += 1
    cases = [
        ({}, (("missing",), ("missing",))),
        ({"mass": None}, (("unknown",), ("missing",))),
        ({"mass": (0, 9, "g")}, (("known", 0, 1), ("missing",))),
        ({"mass": (500, 1, "g"), "length": (125, 1, "mm")},
         (("known", 1, 2), ("known", 1, 8))),
        ({"mass": (1, 2, "kg"), "length": (1, 8, "m")},
         (("known", 1, 2), ("known", 1, 8))),
        ({"mass": (500, 1, "mm"), "length": (1, 0, "m")},
         (("invalid",), ("invalid",))),
        ({"mass": (True, 1, "g"), "length": (1, 1, "MM")},
         (("invalid",), ("invalid",))),
    ]
    for row, expected in cases:
        require(reference(row) == expected == independent(row), (row, expected))
    print("synthetic paired rows:", count)
    print("named hand cases:", len(cases))
    print("equivalent conversions, absent versus unknown versus zero, invalid unit/type: passed")


if __name__ == "__main__":
    main()
