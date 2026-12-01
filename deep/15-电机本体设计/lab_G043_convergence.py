"""Two invented quadrature observables; no FE meshes, hardware or qualification."""
from dataclasses import dataclass
from math import exp, sqrt, log2, isclose

REF_FLUX=exp(1)-1
REF_TORQUE=4/3+REF_FLUX/4
SHIFT=.015


def midpoint(f,n):
    return sum(f((j+.5)/n) for j in range(n))/n


def flux(n):
    return midpoint(exp,n)


def torque(n):
    return midpoint(lambda x:2*sqrt(x)+exp(x)/4,n)


@dataclass(frozen=True)
class Estimate:
    order: float
    extrapolated: float
    fine_indicator: float


def three(us,rel_floor=1e-13):
    a,b,c=us
    x,y=b-a,c-b
    if min(abs(x),abs(y))<=rel_floor*max(1,abs(a),abs(b),abs(c)):
        return None,"resolution floor"
    if x*y<=0:
        return None,"alternating steps"
    if abs(x)<=abs(y):
        return None,"increments do not shrink"
    order=log2(abs(x/y))
    corr=y/(2**order-1)
    return Estimate(order,c+corr,abs(corr)),"usable leading-term estimate"


def verify():
    n=(16,32,64)
    f=[flux(k) for k in n]
    t=[torque(k) for k in n]
    assert f[0]<f[1]<f[2]<REF_FLUX and t[0]>t[1]>t[2]>REF_TORQUE
    af,ft=three(f)
    at,tt=three(t)
    assert 1.99<af.order<2.01 and 1.42<at.order<1.45
    assert abs(af.extrapolated-REF_FLUX)<abs(f[-1]-REF_FLUX)
    assert abs(at.extrapolated-REF_TORQUE)<abs(t[-1]-REF_TORQUE)
    finer,_=three([torque(k) for k in (128,256,512)])
    assert at.order<finer.order<1.50
    shifted,status=three([x+SHIFT for x in t])
    assert isclose(shifted.order,at.order,abs_tol=1e-10)
    assert isclose(shifted.extrapolated-at.extrapolated,SHIFT,abs_tol=1e-10)
    assert abs(shifted.extrapolated-REF_TORQUE)>.014
    assert three((1,1,1))[1]=="resolution floor"
    assert three((0,2,1))[1]=="alternating steps"
    assert three((0,1,3))[1]=="increments do not shrink"
    return tuple(zip(n,f,t)),(af,at,shifted)


if __name__=="__main__":
    rows, (af,at,shift)=verify()
    print("PASS: independent analytic integrals, orders, local indicators, and blocked extrapolations")
    for n,f,t in rows:
        print(n, f"{f:.10f}", f"{t:.10f}")
    for name,est,ref in (("flux",af,REF_FLUX),("torque",at,REF_TORQUE),
                         ("torque with fixed discrepancy",shift,REF_TORQUE)):
        print(name,"p",f"{est.order:.8f}","estimate",f"{est.extrapolated:.10f}",
              "fine indicator",f"{est.fine_indicator:.10f}",
              "difference vs reference",f"{est.extrapolated-ref:+.10f}")
    print("TEACHING ONLY: no real FE mesh or design validation.")
