"""Offline exact and numerical dual map for a fictional classroom card."""
from fractions import Fraction as Q
from itertools import product
import json
import numpy as np

D = ((2, 0), (1, 1), (0, 1))
D2 = ((2, 0), (1, 1), (1, -1))
dot = lambda a, b: sum(x*y for x, y in zip(a, b, strict=True))

def push(d, u):
    return tuple(dot(r,u) for r in d)

def pull(d, f):
    return tuple(dot(c,f) for c in zip(*d, strict=True))

def check(test, label):
    if not test:
        raise RuntimeError(label)

def main():
    n = 0
    for d in (D, D2):
        a = np.array(d, dtype=np.float64)
        for f in product(range(-2, 3), repeat=3):
            for u in product(range(-2, 3), repeat=2):
                v, p = push(d,u),pull(d,f)
                check(dot(f,v) == dot(p,u),'pairing')
                check(np.array_equal(a @ u, v),'numerical forward')
                check(np.array_equal(a.T @ f, p),'numerical dual')
                n += 1
    a = np.array(D, dtype=np.float64)
    k = (1,-2,2)
    f1, f2 = (1,1,0),(2,-1,2)
    check(pull(D,k) == (0,0),'invisible direction')
    check(pull(D,f1) == pull(D,f2) == (3,1),'same observed label')
    f_star = (Q(10,9), Q(7,9), Q(2,9))
    least, _, rank, _ = np.linalg.lstsq(a.T,(3,1),rcond=None)
    check(rank == 2 and np.allclose(least,np.array(f_star,dtype=float),rtol=0,atol=1e-12),'min norm')
    check(dot(f_star,k) == 0 and pull(D,f_star) == (3,1),'orthogonal oracle')
    check(pull(D2,f1) != pull(D2,f2),'stale configuration rejection')
    check(pull(D,(1,1,1)) == (3,2) and dot((3,2),(1,-1)) == 1,'negative test witness')
    print(json.dumps({'families':n,'p':[3,1],'blind':list(k),
                      'min_norm':list(map(str,f_star)),'controls':6}, sort_keys=True))

if __name__ == '__main__':
    main()
