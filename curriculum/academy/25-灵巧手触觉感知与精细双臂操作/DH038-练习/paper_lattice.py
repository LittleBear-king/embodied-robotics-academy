from fractions import Fraction as F
from itertools import product
from math import isqrt

import numpy as np


BOUND = 4
ax = np.arange(-BOUND, BOUND+1)
X,Y = np.meshgrid(ax,ax,indexing="ij")
SIDES = (None, -1, 0, 1)


def params(a,u,v):
    if a <= 0 or min(u,v) < 0:
        raise ValueError((a,u,v))
    x = F(u-v+a*a, 2*a)
    return x,F(u)-x*x


def exact(a,u,v,side):
    x,h = params(a,u,v)
    if x.denominator != 1 or h < 0 or h.denominator != 1:
        return ()
    root = isqrt(h.numerator)
    if root*root != h or abs(x) > BOUND or root > BOUND:
        return ()
    return tuple((int(x),y) for y in sorted({root,-root})
                 if side is None or (y>0)-(y<0) == side)


def scan(a,u,v,side):
    if a <= 0 or min(u,v) < 0:
        raise ValueError((a,u,v))
    ok = (X*X+Y*Y == u) & ((X-a)**2+Y*Y == v)
    if side is not None:
        ok &= np.sign(Y) == side
    return tuple(zip(X[ok].tolist(), Y[ok].tolist()))


def third(points,c,d,w):
    return tuple((x,y) for x,y in points if (x-c)**2+(y-d)**2 == w)


def need(test,name):
    if not test:
        raise RuntimeError(name)


def main():
    count = 0
    for a,u,v,side in product((2,3,4),range(33),range(33),SIDES):
        need(exact(a,u,v,side) == scan(a,u,v,side), (a,u,v,side))
        count += 1

    pts = exact(4,5,13,None)
    need(pts == ((1,-2),(1,2)), "mirror")
    need(exact(4,5,13,1) == ((1,2),) and exact(4,5,13,0) == (), "side")
    need(exact(4,4,4,0) == ((2,0),) and exact(4,4,4,1) == (), "tangent")
    need(params(4,1,1)[1] < 0 and exact(4,1,1,None) == (), "no real crossing")
    need(params(4,6,14)[1] == 5 and exact(4,6,14,None) == (), "noninteger roots")
    need(third(pts,0,1,2) == ((1,2),) and third(pts,0,1,6) == (), "off-axis")
    need(third(pts,0,0,5) == pts, "collinear")
    need(exact(4,32,16,None) == ((4,-4),(4,4)) and exact(4,41,25,None) == (), "grid edge")
    for fn in (exact,scan):
        try:
            fn(0,1,1,None)
        except ValueError:
            pass
        else:
            raise RuntimeError("coincident anchor accepted")
    print(f"paper only: {count} exact dictionaries and 9 fixed controls")
    print("algebraic grid reconstruction and NumPy direct masks agree")


if __name__ == "__main__":
    main()
