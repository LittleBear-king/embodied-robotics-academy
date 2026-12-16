from fractions import Fraction as F
from itertools import combinations, product
import json
import numpy as np


def need(ok, message):
    if not ok:
        raise RuntimeError(message)


def exact_row(s):
    q = s * (1 - s)
    return (1 - s, s, q, q * (2 * s - 1))


def numeric_rows(samples):
    x = np.array(samples, dtype=float)
    # Power-basis expansion of the four paper modes.
    powers = np.column_stack((np.ones(len(x)), x, x*x, x*x*x))
    basis = np.array([[1, 0, 0, 0], [-1, 1, 1, -1], [0, 0, -1, 3], [0, 0, 0, -2]])
    return powers @ basis


def rank_exact(rows):
    rows = [list(map(F, row)) for row in rows]
    k = 0
    for j in range(4):
        pick = next((i for i in range(k, len(rows)) if rows[i][j]), None)
        if pick is None:
            continue
        rows[k], rows[pick] = rows[pick], rows[k]
        pivot = rows[k][j]
        rows[k] = [x / pivot for x in rows[k]]
        for i in range(k + 1, len(rows)):
            coefficient = rows[i][j]
            rows[i] = [x - coefficient * y for x, y in zip(rows[i], rows[k])]
        k += 1
    return k


def rank_numeric(arr):
    if not len(arr):
        return 0
    return int(np.count_nonzero(np.linalg.svd(arr, compute_uv=False) > 1e-12))


def readings(rows, coefficients):
    return [sum(x*y for x,y in zip(row, coefficients)) for row in rows]


def main():
    points = tuple(map(F, ("0", "1/4", "1/2", "3/4", "1")))
    targets = [*map(exact_row, points), (F(1,2), F(1,2), F(1,6), F(0)), (0,0,0,1)]
    layouts, predictions, assays = 0, 0, 0
    for k in range(len(points) + 1):
        for subset in combinations(points, k):
            rows = list(map(exact_row, subset))
            arr = numeric_rows(subset)
            r = rank_exact(rows)
            need(r == rank_numeric(arr), "rank mismatch")
            for target in targets:
                ext = np.vstack((arr, np.array(target, dtype=float)))
                need((rank_exact([*rows, target]) == r) == (rank_numeric(ext) == r),
                     "task functional mismatch")
                assays += 1
            for coef in product((-1, 0, 1), repeat=4):
                p = readings(rows, coef)
                q = arr @ np.array(coef, dtype=float)
                need(np.allclose(np.array(p, dtype=float), q, rtol=0, atol=1e-12), "prediction")
                predictions += 1
            layouts += 1

    endpoints = [exact_row(F(0)), exact_row(F(1))]
    center = exact_row(F(1,2))
    ql = exact_row(F(1,4))
    qr = exact_row(F(3,4))
    hidden = (0, 0, 0, 4)
    cases = (
        (readings(endpoints, (0, 0, 4, 0)) == [0, 0], "even hidden mode"),
        (readings([*endpoints, center], hidden) == [0, 0, 0], "center blind odd mode"),
        (readings([ql, qr], hidden) == [-F(3,8), F(3,8)], "off-center odd witness"),
        (rank_exact([*endpoints, center, center]) == 3, "repeat no structural rank"),
        (rank_exact([*endpoints, ql, qr]) == 4, "two different interior points enough"),
        (readings([ql, qr], (1,3,4,2)) == [F(33,16), F(55,16)], "baseline subtraction witness"),
        (rank_exact([*endpoints, center, targets[-2]]) == 3, "integral identifiable without full rank"),
        (rank_exact([*endpoints, center, targets[-1]]) == 4, "odd mode still not identified"),
        (rank_exact([*endpoints, center, exact_row(F(51,100))]) == 4,
         "nearby points are exactly distinct"),
    )
    for ok, label in cases:
        need(ok, label)
    print(json.dumps({"layouts": layouts, "predictions": predictions,
                      "task_assays": assays, "controls": len(cases),
                      "tracks": ["Fraction_elimination", "NumPy_SVD_power_basis"],
                      "scope": "fictional_drawings"}, sort_keys=True))


if __name__ == "__main__":
    main()
