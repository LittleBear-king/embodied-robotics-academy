from collections import defaultdict
from fractions import Fraction as F
from itertools import product

import numpy as np


def exact(rows):
    if not rows:
        raise ValueError("empty")
    groups = defaultdict(list)
    for group, x, y in rows:
        groups[group].append((x, y))

    def stats(points):
        n = len(points)
        xs = F(sum(x for x, _ in points), n)
        ys = F(sum(y for _, y in points), n)
        return xs, ys, F(sum(x*y for x, y in points), n) - xs*ys

    overall_x, overall_y, total = stats([(x, y) for _, x, y in rows])
    within = between = F(0)
    for points in groups.values():
        x, y, cov = stats(points)
        p = F(len(points), len(rows))
        within += p * cov
        between += p * (x-overall_x) * (y-overall_y)
    return total, within, between


def centered(rows):
    if not rows:
        raise ValueError("empty")
    g, x, y = np.asarray(rows).T
    p = np.column_stack((x,y)).astype(float)
    residual = np.empty_like(p)
    centers = np.empty_like(p)
    for key in set(g):
        m = g == key
        centers[m] = p[m].mean(axis=0)
        residual[m] = p[m] - centers[m]
    offset = centers - p.mean(axis=0)
    pooled = p - p.mean(axis=0)

    def cross(a,b):
        return float(np.mean(a[:,0] * b[:,1]))

    if max(abs(cross(residual,offset)), abs(cross(offset,residual))) > 2e-14:
        raise RuntimeError("mixed residual term")
    return cross(pooled,pooled), cross(residual,residual), cross(offset,offset)


def require(test, name):
    if not test:
        raise RuntimeError(name)


def compare(rows):
    a, b, c = exact(rows)
    require(a == b+c, ("closure", rows))
    require(np.allclose([float(a),float(b),float(c)], centered(rows), rtol=0, atol=2e-14),
            ("dual track", rows))
    return a,b,c


def main():
    count = 0
    for values in product(range(-1,2), repeat=8):
        compare(tuple((i//2, values[2*i], values[2*i+1]) for i in range(4)))
        count += 1
    seed = ((0,1,7), (0,3,9), (1,7,1), (1,9,3))
    require(compare(seed) == (-8,1,-9), "sign flip")
    require(compare(seed + seed[:2]) == (-7,1,-8), "unbalanced sizing")
    require(compare(seed[::-1]) == (-8,1,-9), "row permutation")
    require(compare(tuple((g,x+100,y-10) for g,x,y in seed)) == (-8,1,-9), "shift")
    require(compare(((0,1,9),(0,3,7),(1,7,3),(1,9,1))) == (-10,-1,-9), "broken pairs")
    require(compare(tuple((i,x,y) for i,(_,x,y) in enumerate(seed))) == (-8,0,-8), "singletons")
    require(compare(tuple((0,x,y) for _,x,y in seed)) == (-8,-8,0), "merged")
    for solver in (exact, centered):
        try:
            solver(())
        except ValueError:
            pass
        else:
            raise RuntimeError("accepted empty table")
    print(f"paper only: {count} exhaustive tables, 8 fixed controls")
    print("exact summary and centered NumPy agree")


if __name__ == "__main__":
    main()
