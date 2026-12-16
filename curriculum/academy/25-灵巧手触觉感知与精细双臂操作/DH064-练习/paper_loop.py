from itertools import product
import json
import numpy as np


def rotate(r, v):
    x, y = v
    return ((x, y), (-y, x), (-x, -y), (y, -x))[r % 4]


def compose(first, second):
    a, (x, y) = first
    b, t = second
    u, v = rotate(a, t)
    return (a + b) % 4, (x + u, y + v)


def inverse(p):
    a, (x, y) = p
    return (-a) % 4, rotate(-a, (-x, -y))


def matrix(p):
    a, (x, y) = p
    theta = np.pi * a / 2
    c, s = np.cos(theta), np.sin(theta)
    return np.array([[c, -s, x], [s, c, y], [0, 0, 1]], dtype=float)


def point(p, q):
    a, (x, y) = p
    u, v = rotate(a, q)
    return x + u, y + v


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def close(a, b):
    return np.allclose(a, b, rtol=0, atol=1e-12)


def main():
    translations = ((0, 0), (1, 0))
    items = tuple(product(range(4), translations))
    common = (1, (2, -1))
    shift = (1, (1, 2))
    checked = 0
    for a, b, c, d in product(items, repeat=4):
        pa, pb = compose(a, b), compose(c, d)
        ma, mb = matrix(a) @ matrix(b), matrix(c) @ matrix(d)
        resid = compose(inverse(pa), pb)
        solved = np.linalg.solve(ma, mb)
        require(close(matrix(resid), solved), "closure matrix")
        require((resid == (0, (0, 0))) == (pa == pb), "identity iff paths match")
        for q in ((0, 0), (2, 0), (0, 1)):
            require(close(point(resid, q), (solved @ [*q, 1])[:2]), "point witness")
        common_resid = compose(inverse(compose(common, pa)), compose(common, pb))
        require(common_resid == resid, "common base cancels")
        shifted_resid = compose(inverse(compose(pa, shift)), compose(pb, shift))
        require(shifted_resid == compose(compose(inverse(shift), resid), shift), "conjugation")
        checked += 1

    pa = compose((1, (2, 0)), (0, (1, 0)))
    pb = compose((0, (1, 1)), (1, (2, 0)))
    controls = (
        (pa == (1, (2, 1)), "hand composition"),
        (compose(inverse(pa), pb) == (0, (0, -1)), "paper residual frame"),
        (inverse((1, (1, 0))) == (3, (0, 1)), "inverse translation rotates"),
        (point((1, (0, 0)), (0, 0)) == (0, 0)
         and point((1, (0, 0)), (2, 0)) == (0, 2), "origin masks rotation"),
        (point((1, (2, -2)), (2, 0)) == (2, 0), "one witness can be fixed"),
        (compose((1, (0, 0)), (0, (1, 0))) != compose((0, (1, 0)), (1, (0, 0))),
         "order not commutative"),
        (compose(compose(inverse((0, (2, 0))), (1, (0, 0))), (0, (2, 0)))
         == (1, (-2, 2)), "object-origin changes translation"),
        (compose((3, (0, 0)), (1, (0, 0))) == (0, (0, 0)), "modular quarter turns"),
    )
    for ok, label in controls:
        require(ok, label)
    print(json.dumps({"cases": checked, "controls": len(controls),
                      "tracks": ["C4_exact_pair", "NumPy_homogeneous_solve"],
                      "evidence": "fictional_paper_chain"}, sort_keys=True))


if __name__ == "__main__":
    main()
