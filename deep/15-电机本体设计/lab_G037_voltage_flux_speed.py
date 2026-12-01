"""Synthetic steady-state slice, no real controller, tuning or operation."""
from math import sqrt, isclose

P=2
LIMIT=1.25
R=.2
LQ=.35
FIXED_IQ=.6


def applied(wm, psi, iq):
    if min(wm,psi,iq)<0:
        raise ValueError("this demonstration uses nonnegative coordinates")
    we=P*wm
    return -we*LQ*iq, R*iq+we*psi


def v2(wm, psi, iq):
    vd,vq=applied(wm,psi,iq)
    return vd*vd+vq*vq


def max_iq(wm,psi,limit=LIMIT):
    # Only in this fixed-id=0 nonnegative slice; no full-system conclusion.
    we=P*wm
    q=(we*LQ)**2+R*R
    h=R*we*psi
    c=(we*psi)**2-limit**2
    if c>0:
        return None
    return (-h+sqrt(h*h-q*c))/q


def limit_speed(psi,iq,limit=LIMIT):
    # Independent analytic angle-speed root with fixed nonnegative current.
    a=(LQ*iq)**2+psi*psi
    b=R*iq*psi
    c=(R*iq)**2-limit**2
    if c>0:
        return None
    if a==0:
        return float("inf")
    return (-b+sqrt(b*b-a*c))/a/P


def plot():
    print("map: columns flux=0.0..1.0 in .1; rows mechanical speed; A=fixed iq fits, . zero only/partial, X none")
    for j in range(12,-1,-1):
        w=j/10
        cells=[]
        for k in range(11):
            psi=k/10
            bound=max_iq(w,psi)
            cells.append("X" if bound is None else "A" if bound>=FIXED_IQ else ".")
        print(f"{w:.1f}","".join(cells))


def verify():
    for k in range(21):
        f=k/20
        s=limit_speed(f,FIXED_IQ)
        assert isclose(v2(s,f,FIXED_IQ),LIMIT**2,rel_tol=1e-12)
        assert v2(s+.001,f,FIXED_IQ)>LIMIT**2 and v2(s-.001,f,FIXED_IQ)<LIMIT**2
    for j in range(21):
        s=j/20
        for k in range(21):
            f=k/20
            cap=max_iq(s,f)
            if cap is None:
                assert all(v2(s,f,i/10)>LIMIT**2 for i in range(21))
            else:
                assert isclose(v2(s,f,cap),LIMIT**2,rel_tol=1e-12)
                assert v2(s,f,cap+.01)>LIMIT**2
    assert limit_speed(0,0) == float('inf')
    assert limit_speed(.7,7) is None
    assert max_iq(1,.8) is None
    assert max_iq(1,.625)==0     # closed tangency at iq=0
    assert isclose(max_iq(0,.8),LIMIT/R)
    wright=1.0
    assert v2(wright,.75,FIXED_IQ)>LIMIT**2
    assert v2(wright/P,.75,FIXED_IQ)<LIMIT**2   # caused solely by one speed-label mistake
    wrong_ll_cap=LIMIT*sqrt(3/2)
    assert max_iq(1,.65) is None and max_iq(1,.65,wrong_ll_cap)>0
    return limit_speed(.7,FIXED_IQ),max_iq(.65,.7)


if __name__=="__main__":
    s,c=verify()
    print("PASS: quadratic roots, monotonic slice, empty/tangent, and normalized convention witnesses")
    print("fixed current speed boundary at psi=.7",round(s,8))
    print("fixed speed current boundary at wm=.65, psi=.7",round(c,8))
    plot()
    print("TEACHING ONLY: synthetic body boundary, not a real voltage, control or speed approval.")
