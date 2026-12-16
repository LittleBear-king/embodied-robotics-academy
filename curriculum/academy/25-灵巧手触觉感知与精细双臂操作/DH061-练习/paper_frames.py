from itertools import product
import json
import numpy as np


def require(ok, note):
    if not ok:
        raise RuntimeError(note)


def add(p, q):
    return p[0] + q[0], p[1] + q[1]


def sub(p, q):
    return p[0] - q[0], p[1] - q[1]


def rotate(k, p):
    x, y = p
    return ((x, y), (-y, x), (-x, -y), (y, -x))[k % 4]


def forward(k, t, q):
    return add(rotate(k, q), t)


def inverse(k, t, p):
    return rotate(-k, sub(p, t))


def matrix(k, t):
    phi = k * np.pi / 2
    c, s = np.cos(phi), np.sin(phi)
    return np.array([[c, -s, t[0]], [s, c, t[1]], [0, 0, 1]], dtype=float)


def close(x, y):
    return np.allclose(x, y, rtol=0, atol=1e-12)


def main():
    cases = 0
    poses = ((0, 0), (2, -1), (-1, 3))
    shapes = (((1, 0), (1, 2)), ((0, 0), (-2, 1)), ((1, -1), (1, -1)))
    deltas = (((0, 0), (0, 0)), ((1, 1), (1, 1)), ((1, 0), (0, -1)))
    for r0, r1, t0, t1, qs, ds in product(range(4), range(4), poses, poses, shapes, deltas):
        local0 = qs
        local1 = [add(q, d) for q, d in zip(qs, ds)]
        local = [local0, local1]
        W = [matrix(r0, t0), matrix(r1, t1)]
        desk = [[forward(r, tr, q) for q in ls] for r, tr, ls in zip((r0, r1), (t0, t1), local)]
        for pose, ps, ls in zip(W, desk, local):
            q = np.array([(*m, 1) for m in ls], dtype=float).T
            p = pose @ q
            require(close(p[:2].T, ps), "homogeneous forward differs")
            q_back = np.linalg.solve(pose, np.array([(*m, 1) for m in ps]).T)
            require(close(q_back, q), "homogeneous inverse differs")
            pdelta = sub(ps[1], ps[0])
            qdelta = sub(ls[1], ls[0])
            require(close(pose @ [*qdelta, 0], [*pdelta, 0]), "direction not point")
        for q0, q1, p0, p1 in zip(local0, local1, desk[0], desk[1]):
            diff = sub(p1, p0)
            full = add(add(sub(t1, t0), sub(rotate(r1, q0), rotate(r0, q0))),
                       rotate(r1, sub(q1, q0)))
            require(diff == full, "transport decomposition")
            G = matrix(1, (7, -4))
            same_local = np.linalg.solve(G @ W[1], G @ [*p1, 1])
            require(close(same_local, [*q1, 1]), "gauge must cancel")
        cases += 1

    qA, qB = (1, 0), (1, 2)
    t, r = (3, 1), 1
    pA, pB = forward(r, t, qA), forward(r, t, qB)
    controls = (
        ((pA, pB) == ((3, 2), (1, 2)), "worked rotated drawing"),
        (inverse(r, t, pA) == qA and inverse(0, (0, 0), pA) != qA, "wrong epoch"),
        (sub(pB, pA) == (-2, 0) and rotate(-r, sub(pB, pA)) == (0, 2), "direction swap"),
        (sub(add(qB, (1, 1)), add(qA, (1, 1))) == sub(qB, qA), "common marker drift"),
        (sub(qB, qA) != sub(qA, qB), "identity swap can hide in norm"),
        (sub(pA, qA) != sub(inverse(r, t, pA), qA), "world motion differs from relative"),
        (not close(matrix(r, t) @ [0, 2, 1], matrix(r, t) @ [0, 2, 0]),
         "translation contaminates direction if tagged as point"),
        (inverse(r, t, pB) != rotate(r, sub(pB, t)), "using forward axis in inverse differs"),
    )
    for ok, label in controls:
        require(ok, label)
    print(json.dumps({"cases": cases, "controls": len(controls),
                      "tracks": ["C4_exact_integer", "NumPy_homogeneous"],
                      "scope": "fictional_grid_paper"}, sort_keys=True))


if __name__ == "__main__":
    main()
