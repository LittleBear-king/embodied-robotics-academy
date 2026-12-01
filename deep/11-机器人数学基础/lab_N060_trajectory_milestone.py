"""Offline trajectory baseline: analytic reference, refinement and conditioning."""
from fractions import Fraction as F
from math import exp, expm1, log, log2, isclose

N=(8,16,32,64,128)

def exact(t):
    return .5*t-.75*expm1(-2*t),.5+1.5*exp(-2*t)

def step(x,v,h,mid):
    if mid:
        vm=v+h*(1-2*v)/2
        return x+h*vm,v+h*(1-2*vm)
    return x+h*v,v+h*(1-2*v)

def propagate(n,T=1.,mid=True):
    h=T/n
    x,v=0.,2.
    for _ in range(n):
        x,v=step(x,v,h,mid)
    return x,v

def trajectory_rows():
    truth=exact(1)
    return [(n,abs(propagate(n,mid=False)[0]-truth[0]),
             abs(propagate(n)[0]-truth[0])) for n in N]

def run():
    x,v=exact(1)
    assert 1.148<x<1.149 and .703<v<.704
    for n in N:
        h=1/n
        for mid in [False,True]:
            xx,vv=propagate(n,mid=mid)
            r=1-2*h+(2*h*h if mid else 0)
            assert isclose(vv,.5+1.5*r**n,abs_tol=1e-14)
            assert isclose(xx+vv/2,1.5,abs_tol=1e-14)
    for t in [.25,.75]:
        h=1e-5
        assert isclose((exact(t+h)[0]-exact(t-h)[0])/(2*h),exact(t)[1],abs_tol=1e-9)
    print("PASS analytic trajectory, independent modal recurrence and invariant")
    rows=trajectory_rows()
    for n,eu,mi in rows:
        print(f"n={n:3} h={1/n:.8f} euler_position={eu:.9g} midpoint_position={mi:.9g}")
    assert 1<log2(rows[-2][1]/rows[-1][1])<1.03
    assert 2<log2(rows[-2][2]/rows[-1][2])<2.04
    assert propagate(64,mid=False)[0]>x>propagate(64)[0]
    print("PASS fixed-terminal first/second-order convergence and opposite signs")
    qtarget=log(2)/4+.375
    lo,hi=0.,1.
    for _ in range(40):
        m=(lo+hi)/2
        if exact(m)[0]<qtarget:lo=m
        else:hi=m
    assert lo<=log(2)/2<=hi and hi-lo<=2**-40
    for n in [16,64]:
        h=1/n
        direct=h*sum(exact((i+.5)*h)[1] for i in range(n))
        assert direct<x and abs(direct-x)<h*h
    print("PASS distinct event bracket and direct quadrature of known velocity")
    eps=F(1,1000)
    def fit(b0,b1):
        c=(b1-b0)/eps
        return b0-c,c
    assert fit(F(2),2+eps)==(1,1)
    assert fit(F(2),2+2*eps)==(0,2)
    norma=2+eps
    norminv=(2+eps)/eps
    assert norma*norminv==F(4004001,1000)
    print("PASS exact calibration sensitivity and infinity-norm condition number")
    delta=lambda t:-1 if t<.5 else 1
    assert delta(0)*delta(1)<0 and all(abs(delta(k/16))==1 for k in range(17))
    assert step(0.,2.,1.5,False)[1] < 0 < exact(1.5)[1]
    print("PASS sign jump and invalid coarse step are not certified events")
    assert abs(propagate(64,T=.5)[0]-x)>.4
    assert abs(propagate(64,T=.5)[0]-exact(.5)[0])<3e-5
    assert trajectory_rows()==rows
    print("PASS wrong horizon is caught and data rows reproduce")
if __name__=="__main__":
    run()

