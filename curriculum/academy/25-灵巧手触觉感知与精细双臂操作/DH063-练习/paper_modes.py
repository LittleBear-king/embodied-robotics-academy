from fractions import Fraction as F
from itertools import product
import json
import numpy as np


def require(ok, note):
    if not ok:
        raise RuntimeError(note)


def modes(x, y):
    return (x + y) / 2, (x - y) / 2


def feasible(c, d, box):
    xl, xu, yl, yu = box
    return xl <= c + d <= xu and yl <= c - d <= yu


def slice_d(c, box):
    xl, xu, yl, yu = box
    return max(xl - c, c - yu), min(xu - c, c - yl)


def basic_projection(c, d, box):
    xl, xu, yl, yu = box
    x = min(xu, max(xl, c + d))
    y = min(yu, max(yl, c - d))
    return modes(x, y)


def main():
    rows = list(product(map(F, range(-4, 5)), repeat=2))
    T = np.array([[0.5, 0.5], [0.5, -0.5]])
    exact = [modes(x, y) for x, y in rows]
    values = np.array(rows, dtype=float)
    computed = values @ T.T
    recovered = np.linalg.solve(T, computed.T).T
    require(np.array_equal(computed, np.array(exact, dtype=float)), "mode transform")
    require(np.array_equal(recovered, values), "independent solve")
    for c, d in exact:
        require(max(abs(c+d), abs(c-d)) == abs(c) + abs(d), "diamond identity")

    boxes = [tuple(map(F, b)) for b in ((-4,4,-4,4), (0,4,-2,2), (-3,1,0,2), (1,1,-2,0))]
    grid = tuple(F(k, 2) for k in range(-8, 9))
    checked = 0
    for box in boxes:
        xl, xu, yl, yu = box
        witness = np.array([(x,y) for x,y in product(grid, repeat=2) if xl <= x <= xu and yl <= y <= yu],
                           dtype=float) @ T.T
        for c, d in product(grid, repeat=2):
            low, high = slice_d(c, box)
            present = bool(np.any(np.all(witness == [float(c), float(d)], axis=1)))
            # c,d half-steps give integer x,y, included in the witness grid if in bounds.
            require(present == feasible(c, d, box) == (low <= d <= high), "slice membership")
            chosen = np.array(basic_projection(c, d, box), dtype=float)
            distance = np.sum((witness - [float(c), float(d)]) ** 2, axis=1)
            require(np.array_equal(chosen, witness[np.argmin(distance)]), "projection min")
            checked += 1

    raw = np.array([[-2, -1], [-1, 1], [1, 2], [2, 1]], dtype=float)
    raw -= raw.mean(axis=0)
    sig = raw.T @ raw / len(raw)
    changed = raw @ T.T
    require(np.allclose(changed.T @ changed / len(raw), T @ sig @ T.T, atol=1e-12), "covariance")

    B = boxes[0]
    controls = (
        (not feasible(F(3), F(2), B), "independent axial maxima not joint"),
        (basic_projection(F(3), F(2), B) == (F(5,2), F(3,2)), "Euclidean projection witness"),
        (slice_d(F(3), boxes[1]) == (F(1), F(1)), "singleton slice"),
        (slice_d(F(4), boxes[1])[0] > slice_d(F(4), boxes[1])[1], "empty slice"),
        (modes(F(3), F(1)) == (F(2), F(1)), "half difference convention"),
        (modes(F(1), F(3)) == (F(2), F(-1)), "label swap sign"),
        (modes(F(3), F(3))[1] == 0, "common perturbation cancels"),
        (modes(F(3), F(-3))[0] == 0, "opposed perturbation cancels common"),
    )
    for ok, note in controls:
        require(ok, note)
    print(json.dumps({"pairs": len(rows), "feasibility_projection_cases": checked,
                      "controls": len(controls), "tracks": ["Fraction", "NumPy_grid"],
                      "evidence": "fictional_paper_marks"}, sort_keys=True))


if __name__ == "__main__":
    main()
