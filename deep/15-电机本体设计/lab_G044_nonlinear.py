"""Exact scalar branch-knot exercise, no real material or hardware."""
from dataclasses import dataclass
from fractions import Fraction as F

KNOT=F(1)
CAP=F(2)
SLOPE_LOW=F(2)
SLOPE_HIGH=F(8)
AIR=F(1,2)
TOL=F(1,10**9)


def h(b):
    if not 0<=b<=CAP:
        raise ValueError("outside the synthetic curve table")
    return SLOPE_LOW*min(b,KNOT)+SLOPE_HIGH*max(0,b-KNOT)


def mmf(b):
    return h(b)+AIR*b


def residual(b,s):
    return mmf(b)-s


def inverse_piece(s):
    if not mmf(F(0))<=s<=mmf(CAP):
        return None
    if s<=mmf(KNOT):
        return s/(SLOPE_LOW+AIR)
    return KNOT+(s-mmf(KNOT))/(SLOPE_HIGH+AIR)


@dataclass(frozen=True)
class Report:
    value: F | None
    residual: F | None
    iterations: int
    reason: str


def bracket(s, method="bisect", limit=60):
    lo,hi=F(0),CAP
    if residual(lo,s)>0 or residual(hi,s)<0:
        return Report(None,None,0,"outside curve scope")
    for x in (lo,hi):
        if residual(x,s)==0:
            return Report(x,F(0),0,"endpoint residual")
    x=(lo+hi)/2
    for n in range(1,limit+1):
        d=residual(x,s)
        if abs(d)<=TOL:
            return Report(x,d,n,"residual")
        if d<0:
            lo=x
        else:
            hi=x
        slope=AIR+(SLOPE_LOW if x<KNOT else SLOPE_HIGH)
        y=x-d/slope if method=="newton" else (lo+hi)/2
        if not lo<y<hi:
            y=(lo+hi)/2
        if n<limit:
            x=y
    return Report(x,residual(x,s),limit,"iteration budget exhausted")


def false_small_step(s):
    x=F(0)
    y=x-F(1,10**10)*residual(x,s)
    return y,abs(y-x),abs(residual(y,s))


def verify():
    assert h(KNOT)==SLOPE_LOW and mmf(KNOT)==F(5,2)
    assert inverse_piece(F(5))==F(22,17)
    assert inverse_piece(F(1))==F(2,5)
    assert inverse_piece(F(11))==CAP
    assert inverse_piece(F("2.49"))==F(249,250)
    assert inverse_piece(F("2.51"))==F(851,850)
    assert bracket(F("-0.1")).reason=="outside curve scope"
    for src in (F(0),F(1),F("2.49"),F(5,2),F("2.51"),F(5),F(10),F(11)):
        exact=inverse_piece(src)
        assert exact is not None and residual(exact,src)==0
        for m in ("bisect","newton"):
            ans=bracket(src,m)
            assert ans.value is not None and abs(ans.residual)<=TOL
            assert abs(ans.value-exact)<=TOL/(SLOPE_LOW+AIR)
    assert mmf(CAP)==11
    assert bracket(F(12)).reason=="outside curve scope"
    assert bracket(F(5),"bisect",1).reason=="iteration budget exhausted"
    _,step,r=false_small_step(F(5))
    assert step<TOL and r>1
    return bracket(F(5)),bracket(F(5),"newton")


if __name__=="__main__":
    a,b=verify()
    print("PASS: analytic branch inverse, safeguarded Newton vs bracket, residual guards, knots/endpoints")
    print("paper target 5, exact",str(inverse_piece(F(5))))
    for name,result in (("bisection",a),("safeguarded Newton",b)):
        print(name,result.iterations,float(result.value),float(result.residual),result.reason)
    x,step,r=false_small_step(F(5))
    print("false-small-step",float(step),"true imbalance",float(r))
    print("outside curve:",bracket(F(12)).reason)
    print("TEACHING ONLY: invented H curve, not experimental material, field solver, or approval.")
