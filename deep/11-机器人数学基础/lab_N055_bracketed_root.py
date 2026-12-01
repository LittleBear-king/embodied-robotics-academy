"""Offline signed-root brackets, Newton out-of-bracket and safe fallback."""
from decimal import Decimal as D, localcontext
from math import isfinite

def f(x):return x**3-2*x+2
def df(x):return 3*x*x-2

def start(fn,a,b):
    if not (isfinite(a) and isfinite(b) and a<b):
        raise ValueError("invalid finite interval")
    fa,fb=fn(a),fn(b)
    if not (isfinite(fa) and isfinite(fb) and fa<=0<=fb):
        raise ValueError("not an ascending signed bracket")
    return fa,fb

def bracket(fn,deriv,a,b,x,tol=1e-11):
    fa,fb=start(fn,a,b)
    history=[]
    if fa==0:return a,a,history
    if fb==0:return b,b,history
    if not (a<=x<=b and tol>0):raise ValueError("seed or tolerance")
    for _ in range(256):
        w=b-a
        if w<=tol:return a,b,history
        v=deriv(x) if deriv is not None else 0
        z=x-fn(x)/v if isfinite(v) and abs(v)>1e-14 else float("nan")
        step="newton"
        if not isfinite(z) or not a+w/4<=z<=b-w/4:
            z=a+w/2
            step="bisect"
        if not a<z<b:raise ArithmeticError("grid exhausted")
        fz=fn(z)
        if not isfinite(fz):raise ValueError("nonfinite oracle")
        if fz==0:
            history.append((step,a,b,z,z))
            return z,z,history
        a2,b2=(z,b) if fz<0 else (a,z)
        history.append((step,a,b,a2,b2))
        a,b,x=a2,b2,z
    raise ArithmeticError("step budget")

def run():
    a,b=-3.,0.
    assert f(a)<0<f(b)
    x=0.0
    x1=x-f(x)/df(x)
    x2=x1-f(x1)/df(x1)
    assert x1==1>b and x2==x
    print("PASS naked Newton leaves the bracket and enters a two-cycle")
    root_lo=D("-1.769292354238631416")
    root_hi=D("-1.769292354238631415")
    with localcontext() as ctx:
        ctx.prec=70
        assert f(root_lo)<0<f(root_hi)
    def guarded(x):
        assert a<=x<=b
        y=f(x)
        if abs(y)<1e-12:
            with localcontext() as ctx:
                ctx.prec=70
                return float(f(D.from_float(x)))
        return y
    for derivative,expect in [(None,False),(df,True)]:
        aa,bb,trace=bracket(guarded,derivative,a,b,0)
        assert D.from_float(aa)<=root_lo<=root_hi<=D.from_float(bb)
        assert bb-aa<=1e-11 and f(aa)<=0<=f(bb)
        assert trace[0][0]=="bisect"
        assert any(row[0]=="newton" for row in trace)==expect
        for _,left,right,newleft,newright in trace:
            assert left<=newleft<=newright<=right
            assert f(newleft)<=0<=f(newright)
            assert newright-newleft<=.7500001*(right-left)
    print("PASS independent Decimal bracket and contraction invariants")
    for aa,bb in [(-1,0),(-3,-4)]:
        try:bracket(f,df,aa,bb,(aa+bb)/2)
        except ValueError:continue
        raise AssertionError("bad bracket accepted")
    assert bracket(lambda x:x,lambda x:1,0.,1.,.5)[:2]==(0.,0.)
    print("PASS endpoint root and input contract")
    # Same root with different output units: tiny residual by itself is unsafe.
    tiny=lambda x:1e-12*f(x)
    assert abs(tiny(0))<1e-9 and abs(float(root_lo))>1
    aa,bb,_=bracket(tiny,lambda x:1e-12*df(x),-3,0,0)
    assert aa<=float(root_lo)<=bb
    print("PASS output magnitude threshold does not certify input error")
    local=-2.0
    errs=[]
    for _ in range(4):
        errs.append(abs(local-float(root_lo)))
        local-=f(local)/df(local)
    assert all(a>b>0 for a,b in zip(errs,errs[1:]))
    assert .5<errs[3]/errs[2]**2<1
    print("PASS local Newton can genuinely give fast convergence")
    square=lambda x:(x-1)**2
    assert square(0)>0 and square(2)>0 and square(1)==0
    jump=lambda x:-1 if x<0 else 1
    aa,bb,_=bracket(jump,None,-1,1,0)
    assert aa<0<=bb and abs(jump(aa))==abs(jump(bb))==1
    print("PASS even-multiplicity roots and discontinuous sign changes")
if __name__=="__main__":
    run()

