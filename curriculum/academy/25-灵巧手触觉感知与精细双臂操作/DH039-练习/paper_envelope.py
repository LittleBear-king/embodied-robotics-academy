from fractions import Fraction as F
from itertools import combinations, product

import numpy as np


def consistent(rows,L):
    return bool(rows) and L >= 0 and all(
        abs(y-v) <= L*abs(x-u) for (x,y),(u,v) in combinations(rows,2)
    )


def local(rows,L):
    if not consistent(rows,L):
        return None
    p = sorted(rows)
    a,y = p[0]
    b,z = p[-1]
    high = [y+L*a, z+L*(1-b)]
    low = [y-L*a, z-L*(1-b)]
    for (a,y),(b,z) in zip(p,p[1:]):
        high.append((y+z+L*(b-a))/2)
        low.append((y+z-L*(b-a))/2)
    return min(low),max(high)


def all_cones(rows,L):
    if not consistent(rows,L):
        return None
    p = np.asarray(rows,dtype=float)
    L = float(L)
    xs,ys = p.T
    cuts = np.unique(np.r_[0., xs, 1.])
    lower,upper = [],[]
    for a,b in zip(cuts,cuts[1:]):
        middle = (a+b)/2
        sl = np.where(middle>=xs,L,-L)
        for sign,collector in ((1,upper),(-1,lower)):
            m = sign*sl
            c = ys-m*xs
            tests = [a,b]
            for i,j in combinations(range(len(xs)),2):
                if m[i] != m[j]:
                    x = (c[j]-c[i])/(m[i]-m[j])
                    if a < x < b:
                        tests.append(x)
            v = ys + sign*L*np.abs(np.asarray(tests)[:,None]-xs)
            collector.extend(v.min(axis=1) if sign==1 else v.max(axis=1))
    return float(min(lower)),float(max(upper))


def need(test,name):
    if not test:
        raise RuntimeError(name)


def assess(rows,L,tau):
    pair = local(rows,L)
    if pair is None:
        return "conflict"
    if max(abs(y) for _,y in rows) > tau:
        return "fail"
    return "pass" if max(-pair[0],pair[1]) <= tau else "unknown"


def main():
    count = rejected = 0
    knots = tuple(map(lambda k: F(k,4),range(5)))
    values = (-1,0,1)
    for n in range(1,4):
        for pts in combinations(knots,n):
            for vals in product(values,repeat=n):
                for L in (0,2,4):
                    data = tuple(zip(pts,vals))
                    a,b = local(data,L),all_cones(data,L)
                    need((a is None) == (b is None), data)
                    if a is None:
                        rejected += 1
                    else:
                        need(np.allclose([float(v) for v in a],b,rtol=0,atol=2e-14), data)
                    count += 1
    seed = ((0,0),(F(1,4),0),(1,0))
    need(local(seed,2) == (-F(3,4),F(3,4)), "gap")
    need(assess(seed,2,F(1,2)) == "unknown", "insufficient")
    need(assess(seed+((F(5,8),0),),2,F(1,2)) == "pass", "success")
    need(assess(seed+((F(5,8),F(3,4)),),2,F(1,2)) == "fail", "witness")
    need(local(((F(1,2),1),),2) == (0,2), "untested edges")
    need(local(((0,1),(1,-1)),2) == (-1,1), "sign")
    need(local(((0,0),(1,1)),2)[1] == F(3,2), "offset peak")
    need(assess(((0,0),(F(1,4),1)),2,F(1,2)) == "conflict", "slope")
    need(assess((),2,0) == "conflict", "empty evidence")
    print(f"paper only: {count} finite checks, {rejected} slope conflicts, 9 controls")
    print("local exact certificate and NumPy all-cone intersections agree")


if __name__ == "__main__":
    main()
