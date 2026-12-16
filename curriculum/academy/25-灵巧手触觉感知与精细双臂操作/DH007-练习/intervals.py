"""Fictional normalized strip intervals; no actuator, calibration, or limits."""
from fractions import Fraction as F
from scipy.optimize import linprog

def strict_interval(bounds):
    a,b=map(F,bounds)
    if a>b:
        raise ValueError("reversed interval")
    return a,b

def offsets(ref,l,r):
    a,b=strict_interval(ref)
    j,k=strict_interval(l)
    m,n=strict_interval(r)
    lo,hi=max(j-a,m-b),min(k-a,n-b)
    return (lo,hi) if lo<=hi else None

def lp_offsets(ref,l,r):
    a,b=ref
    rows=[[1.],[-1.],[1.],[-1.]]
    rhs=[float(l[1]-a),float(a-l[0]),float(r[1]-b),float(b-r[0])]
    lo=linprog([1.],A_ub=rows,b_ub=rhs,bounds=[(None,None)],method="highs")
    hi=linprog([-1.],A_ub=rows,b_ub=rhs,bounds=[(None,None)],method="highs")
    if lo.status==hi.status==2:
        return None
    if not lo.success or not hi.success:
        raise RuntimeError((lo.status,hi.status))
    return float(lo.fun),float(-hi.fun)

def shared_strip(ref,d):
    if d is None:
        return None
    a,b=strict_interval(ref)
    lo,hi=strict_interval(d)
    x,y=a+hi,b+lo
    return (x,y) if x<=y else None

def check(ok,label):
    if not ok:
        raise RuntimeError(label)

def main():
    ref=(2,10)
    cases=(
        ((4,5),(12,13),(F(2),F(3)),(F(5),F(12))),
        ((4,5),(14,15),None,None),
        ((4,5),(13,14),(F(3),F(3)),(F(5),F(13))),
        ((-9,13),(-1,21),(F(-11),F(11)),None),
        ((5,5),(11,11),None,None),
    )
    for l,r,want,robust in cases:
        d=offsets(ref,l,r)
        n=lp_offsets(ref,l,r)
        check(d==want and shared_strip(ref,d)==robust,(l,r))
        check((d is None)==(n is None),"lp status")
        if d is not None:
            check(all(abs(float(a)-b)<1e-10 for a,b in zip(d,n)),"lp extrema")
    check(shared_strip((2,10),(0,8))==(F(10),F(10)),"common singleton")
    try:
        offsets(ref,(5,4),(12,13))
    except ValueError:
        pass
    else:
        raise RuntimeError("invalid endpoint interval")
    dl=offsets(ref,(4,5),(12,13))
    check(dl is not None and shared_strip(ref,dl)[0]>4,"outer endpoint witness")
    check(ref[0]+dl[0]==4 and ref[0]+dl[1]==5,"one context allows 4 another excludes")
    print("5 exact/HiGHS cases, 4 singleton/format/quantifier controls; synthetic strips only")
if __name__=="__main__":
    main()
