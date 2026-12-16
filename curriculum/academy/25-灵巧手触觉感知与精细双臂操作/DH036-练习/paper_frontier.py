from fractions import Fraction as F
from itertools import product

import numpy as np


def eligible(rows):
    return tuple((i,x,y) for i,(x,y,k) in enumerate(rows) if k <= 2)


def pairwise(rows):
    f = eligible(rows)
    return {i for i,x,y in f if not any(
        a <= x and b <= y and (a < x or b < y) for _,a,b in f)}


def grouped(rows):
    f = eligible(rows)
    if not f:
        return set()
    ids, xs, ys = np.array(f).T
    chosen, best = set(), None
    for x in np.unique(xs):
        same = xs == x
        local = ys[same].min()
        if best is None or local < best:
            chosen.update(map(int, ids[same & (ys == local)]))
            best = local
    return chosen


def eps(rows, limit):
    band = [(y,x,i) for i,x,y in eligible(rows) if x <= limit]
    if not band:
        return set()
    best = min(band)[:2]
    return {i for y,x,i in band if (y,x) == best}


def supported(rows):
    f = eligible(rows)
    cuts = {F(0), F(1)}
    if not f:
        return set()
    for (_,x,y), (_,a,b) in product(f, repeat=2):
        m = x-y-a+b
        if m:
            t = F(b-y,m)
            if 0 < t < 1:
                cuts.add(t)
    ordered = sorted(cuts)
    tests = cuts | {(p+q)/2 for p,q in zip(ordered,ordered[1:])}
    result = set()
    for t in tests:
        scores = [(t*x+(1-t)*y, i) for i,x,y in f]
        best = min(scores)[0]
        result.update(i for val,i in scores if val == best)
    return result


def require(test, name):
    if not test:
        raise RuntimeError(name)


def main():
    atoms = tuple(product(range(3),range(3),(2,3)))
    checked = 0
    for rows in product(atoms, repeat=3):
        f = eligible(rows)
        union = set().union(*(eps(rows,x) for _,x,_ in f))
        require(pairwise(rows) == grouped(rows) == union, rows)
        checked += 1

    demo = ((0,6,2),(3,4,2),(6,0,2),(4,5,2),(0,0,3),(3,4,2))
    require(pairwise(demo) == {0,1,2,5}, "dropping a distinct tied card")
    require(supported(demo) == {0,2}, "unsupported efficient cards")
    require(eps(demo,3) == {1,5} and eps(demo,2) == {0}, "closed bound")
    require(eps(demo,-1) == set(), "empty")
    bare = ((0,6,2),(3,3,2),(6,0,2))
    require(supported(bare) == {0,1,2}, "breakpoint ties")
    require(pairwise(((0,1,2),(0,4,2))) == {0}, "dominated same x")
    require(not any(x <= 1 and y <= 3 for _,x,y in eligible(demo)), "joint infeasibility")
    require(pairwise(demo[:3]+((4,3,2),)+demo[4:]) == {0,1,2,3,5}, "candidate update")
    print(f"paper only: {checked} exhaustive dictionaries, 8 fixed controls")
    print("pairwise dominance, grouped NumPy, threshold enumeration agree")


if __name__ == "__main__":
    main()
