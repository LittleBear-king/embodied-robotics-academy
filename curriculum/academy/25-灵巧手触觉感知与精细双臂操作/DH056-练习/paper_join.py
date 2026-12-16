from fractions import Fraction as F
from itertools import product
import json
from numpy.polynomial import Polynomial


def require(ok, note):
    if not ok:
        raise RuntimeError(note)


def power(v0, v1, d0, d1, h):
    return Polynomial([float(v0), float(h * d0),
                       float(3 * (v1 - v0) - h * (2 * d0 + d1)),
                       float(-2 * (v1 - v0) + h * (d0 + d1))])


def control(v0, v1, d0, d1, h):
    return [v0, v0 + h * d0 / 3, v1 - h * d1 / 3, v1]


def de_casteljau(q, t):
    q = list(q)
    while len(q) > 1:
        q = [(1 - t) * a + t * b for a, b in zip(q, q[1:])]
    return q[0]


def derivative(q, h, t):
    return de_casteljau([3 * (b - a) / h for a, b in zip(q, q[1:])], t)


def split_half(q):
    levels = [list(q)]
    while len(levels[-1]) > 1:
        prev = levels[-1]
        levels.append([(a + b) / 2 for a, b in zip(prev, prev[1:])])
    return [level[0] for level in levels], [level[-1] for level in reversed(levels)]


def main():
    checked = 0
    for v0, v1, d0, d1, h in product(
        map(F, (0, 1, 2)), map(F, (0, 1, 2)),
        map(F, (-3, -1, 0, 1, 3)), map(F, (-3, -1, 0, 1, 3)),
        map(F, (1, 2, 3)),
    ):
        model = power(v0, v1, d0, d1, h)
        curve = control(v0, v1, d0, d1, h)
        require(curve[0] == v0 and curve[-1] == v1, "endpoint values")
        require(derivative(curve, h, F(0)) == d0 and derivative(curve, h, F(1)) == d1,
                "endpoint slopes in original scale")
        for t in (F(0), F(1, 7), F(1, 3), F(1, 2), F(2, 3), F(1)):
            value = de_casteljau(curve, t)
            slope = derivative(curve, h, t)
            require(abs(float(value) - model(float(t))) < 1e-11, "value disagreement")
            require(abs(float(slope) - model.deriv()(float(t)) / float(h)) < 1e-11,
                    "slope disagreement")
            require(min(curve) <= value <= max(curve), "convex witness")
        checked += 1

    safe = control(F(1, 2), F(1, 2), F(3), F(0), F(1))
    unsafe = control(F(1, 2), F(1, 2), F(3), F(-3), F(1))
    scale = control(F(0), F(1), F(1), F(0), F(3))
    neutral = control(F(0), F(1), F(0), F(0), F(1))
    left, right = split_half(safe)
    controls = (
        (max(safe) == F(3, 2), "sufficient bound inconclusive"),
        (de_casteljau(safe, F(1, 3)) == F(17, 18), "safe exact stationary point"),
        (max(left + right) <= 1, "split bounds sharpen"),
        (de_casteljau(unsafe, F(1, 2)) == F(5, 4), "counterexample to endpoint-only check"),
        (derivative(scale, F(3), F(0)) == 1, "non-unit width"),
        (derivative(scale, F(1), F(0)) != 1, "mutated scale differs"),
        (all(F(0) <= x <= 1 for x in neutral), "positive certificate"),
        (left[-1] == right[0] == de_casteljau(safe, F(1, 2)), "split value matches"),
    )
    for ok, label in controls:
        require(ok, label)
    print(json.dumps({"cases": checked, "checks_per_case": 6, "controls": len(controls),
                      "method": ["Fraction_de_Casteljau", "NumPy_Polynomial"],
                      "scope": "fictional_paper"}, sort_keys=True))


if __name__ == "__main__":
    main()
