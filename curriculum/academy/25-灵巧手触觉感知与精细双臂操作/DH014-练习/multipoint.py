"""Synthetic planar book-keeping only; nothing is connected or commanded."""
from itertools import product
import json
import numpy as np

POINTS = ((-2, 0), (2, 0), (0, 1))

def aggregate(points, vectors, origin):
    ox, oy = origin
    pairs = tuple(zip(points, vectors, strict=True))
    return (sum(v[0] for _, v in pairs), sum(v[1] for _, v in pairs),
            sum((p[0]-ox)*v[1]-(p[1]-oy)*v[0] for p, v in pairs))

def aggregate_numpy(points, vectors, origin):
    pos = np.c_[np.asarray(points)-np.asarray(origin), np.zeros(len(points))]
    vec = np.c_[np.asarray(vectors), np.zeros(len(vectors))]
    return (*vec.sum(axis=0)[:2], np.cross(pos, vec).sum(axis=0)[2])

def check(ok, label):
    if not ok:
        raise RuntimeError(label)

def main():
    zero = ((0,0),)*3
    couple = ((0,-1),(0,1),(0,0))
    invisible = ((1,0),(-1,0),(0,0))
    baseline = ((0,1),(0,1),(0,0))
    moved = ((0,0),(0,2),(0,0))
    edit = ((0,0),(0,0),(1,0))
    origin = (0,0)
    check(aggregate(POINTS,couple,origin)==(0,0,4),'pure moment')
    check(aggregate(POINTS,invisible,origin)==aggregate(POINTS,zero,origin),'invisible redistribution')
    check(aggregate(POINTS,baseline,origin)==(0,2,0),'symmetric')
    check(aggregate(POINTS,moved,origin)==(0,2,4),'same resultant, different moment')
    check(aggregate(POINTS,edit,origin)==(1,0,-1),'off-axis witness')
    check(aggregate(POINTS,baseline,(1,2))==(0,2,-2),'reference change')
    n = 0
    for terms in product((-1,0,1), repeat=6):
        vs = tuple(zip(terms[::2], terms[1::2], strict=True))
        fx, fy, m = aggregate(POINTS,vs,origin)
        for shift in ((1,2),(-2,1)):
            w = aggregate(POINTS,vs,shift)
            check(tuple(aggregate_numpy(POINTS,vs,shift))==w,'library witness')
            check(w==(fx,fy,m-shift[0]*fy+shift[1]*fx),'reference covariance')
            check(aggregate(POINTS[::-1],vs[::-1],shift)==w,'permutation')
            n += 1
    print(json.dumps({'cases':n,'controls':6,'couple':list(aggregate(POINTS,couple,origin))},sort_keys=True))

if __name__ == '__main__':
    main()
