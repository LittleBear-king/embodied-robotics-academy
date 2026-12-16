import math

import numpy as np


R, X0 = 2, 3
REL = ((0,-1),(-1,0),(0,1),(1,0))


def table(k):
    a,b = REL[k % 4]
    x = X0 + R*math.pi*k/2
    return (x,R),(x+R*a,R+R*b)


def numeric(t):
    c = np.stack((X0+R*t, np.full_like(t,R)), axis=-1)
    p = c - R*np.stack((np.sin(t),np.cos(t)), axis=-1)
    return c,p


def near(a,b):
    return np.allclose(a,b,rtol=0,atol=2e-11)


def require(test, name):
    if not test:
        raise RuntimeError(name)


def main():
    indices = np.arange(-100,101)
    t = indices*math.pi/2
    expected = [table(int(k)) for k in indices]
    c,p = numeric(t)
    require(near(np.stack((c,p), axis=1), expected), "integer-quadrant agreement")
    require(near(np.linalg.norm(p-c,axis=1), R), "fixed radius")
    require(np.min(p[:,1]) >= -2e-11, "above line")
    require(near(p[4:]-p[:-4],(2*math.pi*R,0)), "one-turn shift")
    require(near(p[::-1],np.column_stack((2*X0-p[:,0],p[:,1]))), "mirror")

    center, quarter = numeric(np.array([math.pi/2]))
    rotation_only = quarter - (center - np.array([X0,R]))
    backwards = center + np.array([R,0])
    _, other_turn = numeric(np.array([5*math.pi/2]))
    require(not near(quarter,rotation_only), "fixed-center mutation")
    require(not near(quarter,backwards), "sign mutation")
    require(not near(quarter,other_turn), "wrapped-center mutation")
    require(not near(quarter,(center[0,0],0)), "touch-point mutation")
    small = 1e-10
    require(math.isclose(2*R*np.sin(small/2)**2,R*small**2/2,rel_tol=1e-12)
            and 2*R*np.sin(small/2)**2 > 0, "small-angle positive height")

    _, fine = numeric(np.linspace(0,2*math.pi,10001))
    length = float(np.linalg.norm(np.diff(fine,axis=0),axis=1).sum())
    require(0 <= 8*R-length < 2e-6, "polygonal length")
    print(f"paper only: {len(indices)} indexed witnesses, 4 distinct negative models")
    print("radius, floor, turn shift, mirror, small angle and polygonal length verified")


if __name__ == "__main__":
    main()
