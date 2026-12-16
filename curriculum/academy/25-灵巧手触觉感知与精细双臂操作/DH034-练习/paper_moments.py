from fractions import Fraction as F
from itertools import product

import numpy as np
from numpy.polynomial.legendre import leggauss


GRID = (-1, 0, 1)
W = (F(1, 6), F(2, 3), F(1, 6))


def moment(k):
    return F(0) if k % 2 else F(1, k + 1)


def interior(k):
    return F(0) if k % 2 else F(1, 3) ** (k // 2)


def exact(r, s):
    fixed = sum(w * v * x ** r * y ** s
                for (x, w), (y, v) in product(zip(GRID, W), repeat=2))
    return moment(r) * moment(s), fixed, interior(r) * interior(s), interior(r + s)


def tensor(x, w):
    a, b = np.meshgrid(x, x, indexing="ij")
    return a.ravel(), b.ravel(), np.outer(w, w).ravel()


def weighted(points, score):
    x, y, w = points
    return float(w @ score(x, y))


def require(test, name):
    if not test:
        raise RuntimeError(name)


def main():
    x, w = leggauss(2)
    xr, wr = leggauss(4)
    base = tensor(xr, wr / 2)
    fixed = tensor(np.array(GRID), np.array([float(v) for v in W]))
    inner = tensor(x, w / 2)
    diag = (x, x, w / 2)
    models = (base, fixed, inner, diag)
    atol = 2e-14
    for _, _, ws in models:
        require(np.all(ws > 0) and abs(ws.sum() - 1) < atol, "mass")
    for r, s in product(range(7), repeat=2):
        vals = exact(r, s)
        floats = [weighted(points, lambda u, v: u ** r * v ** s) for points in models]
        require(np.allclose(floats, [float(v) for v in vals], rtol=0, atol=atol), (r, s))
        if max(r, s) <= 2:
            require(vals[0] == vals[1] == vals[2], ("contract", r, s))
        if min(r, s) == 0:
            require(vals[2] == vals[3], ("marginal", r, s))
    require(exact(1, 1) == (0, 0, 0, F(1, 3)), "coupled shortcut")
    require(exact(4, 0) == (F(1, 5), F(1, 3), F(1, 9), F(1, 9)), "quartic")
    score = lambda a, b: ((abs(a) <= 0.25) & (abs(b) <= 0.25)).astype(float)
    small = [weighted(model, score) for model in (fixed, inner)]
    require(np.allclose(small, [4 / 9, 0], rtol=0, atol=atol), "local witness")
    require(all(abs(val - 1 / 16) > atol for val in small), "not equal to area")
    print("49 moment pairs x 4 rules; 9 contract pairs, 13 marginal pairs")
    print("paper negative controls: coupled diagonal, fourth degree, local square")


if __name__ == "__main__":
    main()
