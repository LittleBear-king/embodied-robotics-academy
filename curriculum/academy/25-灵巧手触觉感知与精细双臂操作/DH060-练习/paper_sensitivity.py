from fractions import Fraction as F
from itertools import product
import json
import numpy as np


def require(ok, note):
    if not ok:
        raise RuntimeError(note)


def scalar(x, a, b, cap):
    s = x + a
    z = b * s
    y = -cap if z < -cap else cap if z > cap else z
    return s, z, y


def bulk(cases):
    x, a, b, cap = np.array(cases, dtype=np.float64).T
    s = x + a
    z = b * x + b * a
    y = np.maximum(-cap, np.minimum(cap, z))
    return np.column_stack((s, z, y))


def main():
    points = list(product(map(F, range(-3, 4)), (F(-1), F(0), F(1, 2), F(2)),
                          (F(1, 2), F(1), F(2)), map(F, (1, 2, 3, 4))))
    all_expected = [scalar(*row) for row in points]
    all_computed = bulk(points)
    require(np.allclose(np.asarray(all_expected, dtype=float), all_computed, rtol=0, atol=1e-12),
            "point-by-point decomposition")

    factorials, effects = [], []
    for x, a, b, cap in product(map(F, range(-3, 4)), (F(-1), F(0), F(1)),
                                 (F(1, 2), F(1), F(2)), map(F, (1, 2, 3, 4))):
        block = ((x, a, b, cap), (x, a + 1, b, cap),
                 (x, a, b + F(1, 2), cap), (x, a + 1, b + F(1, 2), cap))
        factorials.extend(block)
        y00, y10, y01, y11 = (scalar(*row)[2] for row in block)
        effects.append((y10 - y00, y01 - y00, y11 - y01 - y10 + y00))
    ys = bulk(factorials)[:, 2].reshape(-1, 4)
    contrast = np.array([[-1, 1, 0, 0], [-1, 0, 1, 0], [1, -1, -1, 1]])
    require(np.allclose(ys @ contrast.T, np.asarray(effects, float), rtol=0, atol=1e-12),
            "factorial decomposition")

    f = lambda a, b, cap: scalar(F(0), F(a), F(b), F(cap))[2]
    interaction = lambda cap: f(2, 2, cap) - f(1, 2, cap) - f(2, 1, cap) + f(1, 1, cap)
    kink = [scalar(F(2), h, F(1), F(2))[2] for h in (F(-1, 2), F(0), F(1, 2))]
    b1 = [scalar(F(x), F(0), F(1), F(2))[2] for x in (-1, 1)]
    b2 = [scalar(F(x), F(0), F(2), F(2))[2] for x in (-1, 1)]
    adverse = [scalar(F(-2), F(a), F(1), F(1))[2] for a in (0, 1, 2)]
    controls = (
        (interaction(2) == -1 and interaction(3) == 0 and interaction(4) == 1,
         "clipped interaction signs"),
        (kink == [F(3, 2), F(2), F(2)], "one-sided kink"),
        (sum(b1) == sum(b2) == 0 and sum(y >= 2 for y in b1) != sum(y >= 2 for y in b2),
         "same mean different pass count"),
        (scalar(0, 1, 2, 3)[2] != (2 * 0 + 1),
         "ordering witness"),
        (scalar(0, 1, 2, 3)[1] == scalar(0, 2, 1, 3)[1], "one card cannot distinguish pairs"),
        (scalar(1, 1, 2, 10)[1] != scalar(1, 2, 1, 10)[1], "second card resolves pairs"),
        (adverse == [-1, -1, 0], "negative boundary counterpart"),
        (scalar(0, 100, 2, 1)[2] == scalar(0, 200, 2, 1)[2], "saturated but internal differs"),
        (scalar(0, 2, 1, 2)[2] == 2, "threshold equality included in derived card test"),
    )
    for ok, label in controls:
        require(ok, label)
    print(json.dumps({"point_cases": len(points), "factorial_blocks": len(effects),
                      "controls": len(controls), "tracks": ["Fraction", "NumPy"],
                      "scope": "synthetic_grades"}, sort_keys=True))


if __name__ == "__main__":
    main()
